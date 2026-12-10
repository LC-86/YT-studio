const [id, ...extra] = process.argv.slice(2);
if (!/^reg-\d+-[a-f0-9]{12}$/.test(id ?? "") || extra.length) {
  console.error("用法：npm run withdraw -- <完整登记标识>");
  process.exit(2);
}
const server = process.env.REVIEW_DESK_URL ?? "http://127.0.0.1:5174";
try {
  const res = await fetch(new URL(`/api/registrations/${id}/withdraw`, server), {
    method: "POST",
    headers: { "content-type": "application/json" },
  });
  const body = await res.json();
  if (!res.ok) throw new Error(body.error?.message ?? `HTTP ${res.status}`);
  console.log(`已撤销登记 ${body.id}`);
} catch (e) {
  console.error((e as Error).message);
  process.exit(1);
}
export {};
