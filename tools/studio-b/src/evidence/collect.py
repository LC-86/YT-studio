"""Public HTTPS only. Unknown publishers require an explicit domain -> owner mapping."""
import ipaddress
import json
import os
import re
import socket
from contextvars import ContextVar
from calendar import monthrange
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .common import guard, now

OWNERS = {'openai.com': 'openai', 'anthropic.com': 'anthropic', 'claude.com': 'anthropic',
          'modelcontextprotocol.io': 'modelcontextprotocol', 'deepmind.google': 'google',
          'ai.google.dev': 'google', 'huggingface.co': 'huggingface'}
REPOS = {'codex': 'openai/codex', 'claude code': 'anthropics/claude-code',
         'mcp': 'modelcontextprotocol/modelcontextprotocol'}


FETCH_ROOT = ContextVar('evidence_fetch_root', default=None)
FAKE_IP = ipaddress.ip_network('198.18.0.0/15')


def proxy_active():
    return os.getenv('STUDIO_B_ALLOW_PROXY_FAKE_IP') == '1' or any(
        os.getenv(k, '').strip() for k in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY'))


def public(url):
    u = urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.port not in (None, 443):
        raise ValueError('public HTTPS required')
    host = u.hostname.rstrip('.').lower()
    if u.username is not None or '%' in host:
        raise ValueError('invalid host')
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is None:
        host = host.encode('idna').decode('ascii')
        if (len(host) > 253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', host)
                or host.endswith(('.local', '.internal', '.localhost', '.localdomain', '.lan', '.home.arpa'))):
            raise ValueError('invalid public hostname')
        addresses = [ipaddress.ip_address(a[4][0]) for a in socket.getaddrinfo(host, 443)]
    else:
        addresses = [literal]
    if not addresses:
        raise ValueError('no addresses')
    for addr in addresses:
        if literal is None and addr in FAKE_IP and proxy_active():
            continue
        addr = getattr(addr, 'ipv4_mapped', None) or addr
        if not addr.is_global or addr.is_multicast or addr.is_reserved:
            raise ValueError('private address')
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).hostname != urlsplit(req.full_url).hostname:
            raise ValueError('cross-domain redirect')
        return super().redirect_request(req, fp, code, msg, headers, public(newurl))


def fetch(url):
    guard(FETCH_ROOT.get())
    req = Request(public(url), headers={'User-Agent': 'studio-b-evidence/1.0', 'Accept-Language': 'en'})
    with build_opener(Redirect).open(req, timeout=12) as res:
        data = res.read(5_000_001)
        if len(data) > 5_000_000:
            raise ValueError('oversized document')
        return data.decode('utf8')


class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.skip = False
        self.parts = []
        self.links = []
        self.author = None
        self.feed(raw)
        self.text = ''.join(self.parts).strip()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'style', 'noscript'):
            self.skip = True
        if tag in ('p', 'li', 'br', 'div', 'h1', 'h2'):
            self.parts.append('\n')
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
            if 'author' in (attrs.get('class') or '').split() and not self.author:
                self.author = attrs['href'].strip('/')
        if tag == 'link' and attrs.get('rel') == 'canonical' and attrs.get('href'):
            self.links.insert(0, attrs['href'])

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript'):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def seed(url, owners):
    host = urlsplit(url).hostname
    path = urlsplit(url).path.strip('/').split('/')
    if host in ('x.com', 'twitter.com', 'www.x.com'):
        return None
    root = next((v for k, v in owners.items() if host == k or host.endswith('.'+k)), None)
    kind = 'docs' if 'docs' in url else 'blog'
    target = url
    if host in ('github.com', 'raw.githubusercontent.com') and len(path) >= 2:
        root, kind = path[0].lower(), 'github'
        if len(path) == 2:
            target = f'https://raw.githubusercontent.com/{root}/{path[1]}/HEAD/README.md'
        if len(path) >= 4 and path[2] == 'issues':
            issue = json.loads(fetch('https://api.github.com/repos/' + '/'.join(path[:4])))
            author = issue['user']['login'].lower()
            official = issue['author_association'] in ('MEMBER', 'OWNER', 'COLLABORATOR') or author == root
            return dict(url=url, root_entity=root if official else 'github:'+author,
                        tier='official' if official else 'independent', source_kind=kind,
                        text=issue['body'] or '', title=issue['title'], published_at=issue['created_at'])
    page = Page(fetch(target))
    if host == 'github.com' and len(path) >= 4 and path[2] == 'discussions':
        if not page.author or page.author.lower() == root or 'Maintainer' in page.text:
            return None
        return dict(url=url, root_entity='github:'+page.author.lower(), tier='independent',
                    source_kind='community', text=page.text)
    if not root:
        for href in page.links:
            origin = urljoin(url, href)
            domain = urlsplit(origin).hostname or ''
            if any(domain == k or domain.endswith('.'+k) for k in owners):
                return dict(url=url, origin_url=origin)
        return None
    return dict(url=url, root_entity=root, source_kind=kind, tier='official', text=page.text)


def discover(brief, owners=None):
    owners = OWNERS | (owners or {})
    topic = brief.get('primary_keyword_en') or brief['topic_en']
    seeds = list(brief['seed_urls'])
    if not seeds:
        repo = next((v for k, v in REPOS.items() if k in topic.lower()), None)
        if not repo:
            query = urlencode(dict(q=topic+' in:name', sort='stars', per_page=1))
            items = json.loads(fetch('https://api.github.com/search/repositories?'+query))['items']
            # A popular third-party repository is not an official release.
            repo = next((item['full_name'] for item in items if
                         item['owner']['login'].lower() in owners.values()
                         and item['name'].lower() == topic.lower().replace(' ', '-')), None)
        if repo:
            seeds.append('https://github.com/'+repo)
    docs, checks = [], []
    for url in seeds:
        try:
            doc = seed(url, owners)
            if doc and 'origin_url' in doc:
                origin = seed(doc['origin_url'], owners)
                if origin:
                    docs.append(origin)
            if doc:
                docs.append(doc)
        except (OSError, ValueError, KeyError):
            continue
    current = datetime.fromisoformat(now())
    months = 36 if brief.get('category') == 'principle' else 18
    year, month = divmod(current.year*12 + current.month - 1 - months, 12)
    cutoff = current.replace(year=year, month=month+1,
                             day=min(current.day, monthrange(year, month+1)[1]))
    queries = brief.get('counterexample_queries') or [topic+' limitation OR issue', topic+' regression OR fails']
    if not isinstance(queries, list) or not all(isinstance(q, str) and q.strip() for q in queries):
        raise ValueError('invalid counterexample queries')
    for index, query in enumerate([topic, *queries]):
        try:
            params = urlencode(dict(query=query, tags='comment', hitsPerPage=30,
                                    numericFilters=f"created_at_i>{int(cutoff.timestamp())}"))
            hits = json.loads(fetch('https://hn.algolia.com/api/v1/search?'+params))['hits']
        except (OSError, ValueError, KeyError):
            continue
        matches = []
        for hit in hits:
            body = Page(hit.get('comment_text') or '').text
            try:
                published = datetime.fromisoformat(hit['created_at'])
            except (KeyError, TypeError, ValueError):
                continue
            if (published.tzinfo is None or not cutoff < published <= current
                    or not hit.get('author') or not re.search(r'(?<!\w)'+re.escape(topic)+r'(?!\w)', body, re.I)
                    or not re.search(r'\b(?:AI|LLMs?|GPT|OpenAI|Claude|agents?|models?|prompts?|tokens?|API|'
                                     r'code|coding|developers?|programming|software|CLI|IDE|terminal|GitHub|'
                                     r'repo|compiler|debugging|tests?|Python|JavaScript|SDK)\b', body, re.I)
                    or not re.search(r"\bI(?:'ve| have)? (?:used|ran|tested|tried|use|found|switched|had|built|am using|started|got|experienced|noticed|hit)\b", body, re.I)):
                continue
            url = 'https://news.ycombinator.com/item?id='+hit['objectID']
            doc = dict(url=url, root_entity='hacker-news:'+hit['author'].lower(), tier='independent',
                       source_kind='community', text=body, published_at=hit['created_at'])
            failure = re.search(r'\b(?:broken|bugs?|failed|fails?|crashes|crashed|throws|does not work|'
                                r'limitations?|issues?|regressions?|errors?|unreliable|slower)\b', body, re.I)
            if not index or failure:
                if failure:
                    doc['failure'] = body[max(0, failure.start()-40):failure.end()+150]
                matches.append(doc)
        if index:
            checks.append(dict(query=query, checked_at=now(), found=bool(matches),
                               summary=matches[0]['failure'] if matches else 'HN 检索未见合格反例',
                               source_url=matches[0]['url'] if matches else None))
            docs[0:0] = matches[:1]
        else:
            docs.extend(matches)
    return docs, checks
