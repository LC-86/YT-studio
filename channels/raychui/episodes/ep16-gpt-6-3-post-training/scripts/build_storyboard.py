"""第 16 期全片分镜：P01–P04 的时刻与 build_scene.py 的 T 表一致，P05–P50 用口播词做锚点（画面见 film_a–film_d.py）。

行格式：锚词[#第几次][±秒] | 类别 A/B/C/D | 对象 | 动作前 > 动作后
写出 RUN/v3/storyboard.json 与本期 storyboard_selfcheck.md 的自动统计段（storyboard_stats.md 不落仓，打印到标准输出）。
"""
import json
import re
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
SLUG = "ep16-gpt-6-3-post-training"
RUN = Path("/Volumes/MySSD/80-Runtime/studio-b/runs") / SLUG / "v3"
CLS = dict(A="A_state", B="B_spatial", C="C_pan", D="D_swap")

# 段：(静音可读的意思, 拍表)
S = {}
S["P01"] = ("Zig feeds a practice sheet into a cardboard auto-grader; RUNS? turns green, MATCHES? turns red, a red X is stamped and the sheet is spat back; Zig rubs out the mistake, redraws the house, feeds it again and the big lamp goes green.", """
=0.02|B|practice sheet and grader|the sheet sticks out of the feed slot > Zig pushes it all the way into the machine
=1.92|A|RUNS? gate|lamp amber while the beam scans > lamp green, the sheet drops to the next gate
=3.42|A|practice sheet|MY RENDER shows a tilted house with no roof, unmarked > a red X is stamped over it and the big lamp turns red
=4.38|B|practice sheet|held inside the machine > spat back out at Zig, who jumps
=5.46|A|red X on the sheet|X covers the bad render > Zig's eraser rubs it away
=5.78|A|MY RENDER picture|tilted house, no roof, tree askew > Zig's red pen straightens it and the roof lands
=6.98|B|corrected sheet|lying on the book stack > pushed back into the grader, TRY 2 is written
=8.16|A|RUNS? gate|lamp off > lamp green on the second pass
=8.98|A|MATCHES? gate and main lamp|amber > both green and the needle swings to YES
=9.42|B|passed sheet|inside the machine > flies out of the right side onto the clear desk""")
S["P02"] = ("The same passed sheet opens into a 3D house and the code that draws it, next to a GPT-6.3 ASTRA tag; a hand-lettered THEORY strip goes over the tag, both pages point back into the grader, and CONFIRMED RECIPE is struck out.", """
=9.74|C|camera|framed on the grader > follows Zig and the sheet to the desk on its right
=10.86|D|GPT-6.3 tag|empty desk > tag with the official white icon lands
=11.95|A|ASTRA line|tag reads GPT-6.3 > ASTRA is written with a yellow swipe
=12.42|B|practice sheet|closed page > Zig walks the page edge to half open, lets go, and it opens into a 3D scene and an editor
=13.62|A|editor page|empty numbered lines > three big lines of scene code are typed
=15.08|A|GPT-6.3 ASTRA tag|no qualifier > THEORY strip is slapped on
=15.80|A|3D and CODE headings|bare headings > 'does it look right?' and 'does it run?' are written beside them
=17.05|B|arrow from both pages|pages stand alone > an ink line runs under his shoes and links both pages back into the grader
=18.12|A|two questions|unanswered > each gets a green tick
=18.72|D|OpenAI note|empty space above the sheet > 'OpenAI hasn't said this is why' lands while Zig shrugs
=18.95|A|old tag and open sheet|full contrast > fade back behind the note
=19.74|A|word hasn't|plain > underlined in red
=22.05|A|THEORY strip|plain > ringed in red
=22.82|D|recipe stamp|not on the desk > CONFIRMED RECIPE is stamped large over the faded code page
=23.30|A|recipe stamp|readable claim > struck out and knocked crooked""")
S["P03"] = ("Zig walks back, presses the red button and the grader prints a ticket: CAN A MACHINE GRADE IT? with three ticked lines.", """
=23.94|C|camera|on the open sheet > back on the grader with Zig
=25.36|A|red button|up > pressed, the grader wakes up and shakes
=25.60|B|question ticket|inside the machine > printed out of the feed slot
=26.95|A|ticket line 1|blank > 'how it works'
=28.30|A|ticket line 2|blank > 'try it on your agent'
=30.30|A|ticket line 3|blank > 'where it fails' with a red tick""")
S["P04"] = ("Camera pushes in: RUNS? lights up, MATCHES? lights up, then Zig pulls a mint-green third gate from behind the machine, swings it level at lower right and pushes it home with his palm on its end; it reads NO CHEATING? / our addition, and green means it passes.", """
=31.65|C|camera|wide on the desk > pushed in on the grader
=32.50|A|red button|up > pressed by Zig, rollers start and the lamp goes amber; the lever stays still
=35.06|A|RUNS? gate|unlit > lit and swiped yellow
=36.03|A|MATCHES? gate|unlit > lit and swiped yellow
=36.40|B|third gate board|hidden behind the machine > pulled out by its right end in Zig's hand and swung level at lower right
=37.14|B|grader body|two gates > the third gate is pushed in level from the right, his palm on its end until it seats
=37.98|A|third gate|blank mint board > NO CHEATING? is written and new striped tape goes on
=39.50|A|third gate|no credit > 'our addition' label is stuck under it""")
S["P05"] = ("The open sheet becomes the main example: a TARGET picture, the code, a render on a light table, the two overlaid, then back to the code.", """
grounded|C|camera|on the grader > walks right with Zig to the open sheet
follow|B|GPT-6.3 tag, OpenAI note and recipe stamp|taped round the open sheet > peeled off and carried aside by Zig, so only the picture and the code are left
CodingDINO|A|open sheet header|plain practice sheet > labelled CodingDINO, open source
image|A|3D picture|unnamed > stamped TARGET
writes|A|editor page|empty > code for the scene is typed
renders|B|render print|flat roll under the editor > pulled out onto the light table, house roofless
compares|B|target outline|off the render > slides in from the target's side and settles over the render as green outlines
edits|A|code line 2 (roof)|same weight as the others > the other lines fade and it is ringed, a red arrow runs back from the mismatch""")
S["P06"] = ("The grader asks RUNS? first: success hands the model a picture, failure hands it an ERROR REPORT; the broken line is fixed, the picture prints again, then a visual score bar fills as the render gets closer to the outline.", """
run|A|RUNS? tab on the light table|grey > amber, code is being run
picture|A|MATCHES? tab|grey > amber
works|B|render print|first print on the light table > RUNS? goes green and a new print slides up, its roof crooked against the outline
not|D|error report|picture on the table > line 2 turns into roof(null), RUNS? goes red, the table is empty and ERROR REPORT, line 2: roof is null, drops out
training|A|code line 2 and the print|roof(null), no picture > line 2 is fixed, RUNS? goes green and the picture prints again
close|A|render under the outline|roof crooked > roof settles into the green outline, the score bar grows and MATCHES? goes green""")
S["P07"] = ("Training: passes turn a dial on the MODEL box so the model itself changes; rerunning checks only writes a score on a card and the MODEL box stays the same.", """
agentic|A|loop around the sheet|unnamed > labelled agentic reinforcement learning
updates|A|MODEL box dials|all at the old setting > dials turn after a green pass
outcomes|A|loop label|one line > 'post-training' is written under it
difference|B|desk in front of Zig|one MODEL box > split into TRAINING and RERUN CHECKS halves
itself|A|MODEL box on the training side|old dials > new dials ringed
rerunning|A|score card on the rerun side|blank > a score is written
won't|A|MODEL box on the rerun side|looks active > locked with tape, dials do not move""")
S["P08"] = ("After loop training the first draft starts closer and fewer renders are needed; the short line 'gradeable -> practice' is written as the core idea.", """
authors|A|draft strip|unlabelled > 'reported by the authors'
initial|A|first draft picture|badly tilted > nearly matches the outline
cuts|A|row of renders marked ILLUSTRATION|long row > all but a few are crossed off
core|B|Zig|on the right of the light table > walks round to its left, the old renders are put away
grade|A|RUNS? and MATCHES? tabs|amber > green
practice|A|core line|blank > GRADE IT → PRACTICE IT is written""")
S["P09"] = ("A red line stops between the loop and the GPT-6.3 ASTRA tag: OpenAI hasn't said. Two open question notes stay unanswered.", """
Still|A|line from the loop to the ASTRA tag|no line > drawn toward the tag
hasn't|A|line to the ASTRA tag|running toward the tag > cut short by a red bar and THEORY is ringed
different|D|question note 1|empty desk > 'different data?' lands
time|D|question note 2|empty desk > 'more time to think?' lands
can't|A|both question notes|open > each gets a question mark, neither is ticked""")
S["P10"] = ("Zig lifts a magnifier and walks to the clue table.", """
clues|B|magnifier|lying on the sheet > carried by Zig to the clue table
stop|A|clue table edge|plain > a red stop line is drawn across it""")
S["P11"] = ("A hand-cut car nose is reshaped, air lines run over it, and the result bends the next nose.", """
Mazda|D|clue note|blank table > OpenAI x Mazda report note lands
reshape|A|paper car nose|old curve > bent into a new curve by Zig
OpenFOAM|A|air lines|still > flow over the nose and tangle
guide|A|paper car nose|current shape > reshaped under Zig's hands, the result slip beside it""")
S["P12"] = ("Dozens of nose shapes, one wins: local pressure deficit down 12.8%. The whole car is then tested and total drag goes up.", """
dozens|A|row of nose cut-outs|one shape > fans out into dozens
24|A|clock|stopped > its hand spins for 24 hours
12.8%|A|local pressure deficit bars|only the production panel bar > Astra's shorter bar is drawn, 12.8% lower
over|A|nose of the car|unmarked > only the nose area is shaded, its card reads local pressure deficit -12.8%
not|A|'not whole-car drag' note|implied win > written and underlined in red
higher-fidelity|B|car cut-out|nose only > unfolds into the whole car
rose|A|total drag arrow|flat > climbs in red
wake|A|air behind the car|smooth > curls into a messy wake""")
S["P13"] = ("Simulations go through the grader as training tasks for an INTERNAL MODEL; its bar grows 0.26 to 0.52, while the separate ASTRA bar stays between 0.21 and 0.25.", """
fluid|D|simulation cards|empty table > three cards land side by side
internal|A|model box|unnamed > labelled INTERNAL MODEL
graded|B|simulation cards|loose on the table > all three pushed along by Zig into the TRAINING TASKS tray
unseen|B|new task card|off the table > dropped onto the model box as an unseen task
0.26|A|internal model bar|empty > rises to 0.26
0.52|A|internal model bar|0.26, with a mark left there > grows to exactly twice that length
Astra|A|ASTRA bar|empty > wobbles between 0.21 and 0.25 on the same scale and zero line""")
S["P14"] = ("The gain is ringed on INTERNAL MODEL only; the arrow to GPT-6.3 ASTRA is cut.", """
gain|A|0.26 to 0.52 growth|plain > ringed with INTERNAL MODEL
not|A|ASTRA name|beside the gain > separated by a red bar
workflows|A|training tray|plain > ringed
trained|A|'how Astra was trained?' note|standing > struck out""")
S["P15"] = ("Zig walks back to the main example; a name tag says independent open source, and OPENAI RELEASE is struck.", """
back|C|camera|on the car table > walks with Zig to the clipping board, where the main example print is already lying
independent|D|project tag|plain board > CodingDINO, Qize Yu and co-authors
Astra|A|'Astra experiment' note|standing > struck out
release|A|'OpenAI release' note|standing > struck out""")
S["P16"] = ("Four format tabs light up, then a real repository clipping lands and the quote is circled while three prints act it out: compare, edit, render again.", """
SVG|A|format tabs|four grey tabs > SVG, HTML, Three.js, Blender are ticked in turn
repository|D|clipping CL01|empty board > real README clipping lands, cropped to the quote and enlarged for phones
model|A|quote in CL01|plain text > circled in red
compare|D|print 1|empty desk > COMPARE print lands, mismatch visible
edit|B|print 2|roof off > the roof is set down on the house
render|D|print 3|two prints > RENDER AGAIN print lands, clean""")
S["P17"] = ("The second real clipping is circled; the score board checks a valid finish and a render first; only a yes leads on to MATCHES?, a no leads straight to 0.", """
score|A|score board|no board > TRAINING SCORE board is set up
repository's|D|clipping CL02|print row > real README clipping lands, cropped to the quote and enlarged for phones over it
Trajectory|A|quote in CL02|plain > circled in red
validity|A|first gate|blank > VALID FINISH + RENDER? drops in
consistency|A|second gate|blank > a green yes arrow leads down to MATCHES?
without|B|unfinished sheet|beside the board > tossed up by Zig at the first gate and bounced back
zero|A|score board|yes path open > yes path fades, a red no arrow leads to 0
depth|A|3D print|flat > depth lines are drawn behind the house""")
S["P18"] = ("Same weights, renderer unplugged: the single-pass model still keeps 85.4% of the multi-turn quality on average.", """
without|A|renderer plug|in the socket on the model box > gripped and pulled out by Zig on its one cord, the lamp dies, the plug drops
same|A|two model boxes|two separate boxes > joined by a SAME WEIGHTS strip, all three dials read the same
single|B|code sheet|beside the box > pushed into the box once by Zig
12|A|metric ticks|model boxes cleared, only the authors' note left > twelve ticks are drawn
85.4%|A|quality bar|full multi-turn bar > the single-pass bar fills to 85.4%
suggests|A|85.4% result|plain > ringed as their experiment
off|A|renderer|faded back > shown again with its lamp dark""")
S["P19"] = ("A red SUBSCRIBE button slides up onto the light table and Zig presses it.", """
subscribe|A|SUBSCRIBE button|up on the light table > pressed by Zig, turns SUBSCRIBED
week|A|week strip|empty > one AI tool a week is ticked""")
S["P20"] = ("A new sheet, YOUR AGENT, is pushed up to the same grader.", """
test|C|camera|on the clipping board > follows Zig back to the grader
own|D|YOUR AGENT sheet|empty book stack > YOUR AGENT sheet drops in
recipe|B|'OpenAI's recipe?' slip|over the sheet > tossed away as Zig throws both hands up
borrow|B|YOUR AGENT sheet|on the book stack > pushed up to the grader by Zig
mindset|B|RUNS? and MATCHES? plates|on the grader only > copies slide out and sit over the YOUR AGENT sheet""")
S["P21"] = ("Zig keeps slapping new words on a prompt and rolling dice while the lamp flips red and green; it is all swept away and a three-part wheel appears: analyze, measure, improve.", """
guide|D|evaluation guide slip|empty desk > OpenAI evaluation guide lands
prompt-and-pray|B|first die|in Zig's hand > thrown onto the desk beside a PROMPT card
tweak|A|PROMPT card and its lamp|'Be helpful.' > slapped into 'Be VERY helpful!!', the lamp flips red then green
guesswork|A|PROMPT card and its lamp|'Be VERY helpful!!' > 'Pls don't break', the lamp flips, then Zig throws the second die
hope|A|PROMPT card and its lamp|'Pls don't break' > 'Be helpful??', the lamp ends on red
nothing|A|prompt-and-pray note|clean > crossed out
Instead|B|dice|on the desk > swept off by Zig
flywheel|D|hand-cut wheel|no wheel > a flywheel is set on its stand
analyze|A|wheel part 1|blank > ANALYZE is written
measure|A|wheel part 2|blank > MEASURE is written
iterate|A|wheel|stopped > IMPROVE is written and Zig spins it with his hand on the rim""")
S["P22"] = ("One check at launch versus a check you can rerun each time something changes; scoring leaves the model unchanged.", """
before|A|BEFORE LAUNCH note|open > ticked once and put away
reusable|D|change cards|empty desk > PROMPT, SETTINGS and EDGE CASE cards are pulled in
prompt|A|PROMPT tag|unchanged > changed, Zig's hand turns the wheel once
settings|A|SETTINGS tag|unchanged > changed, Zig's hand turns the wheel again
edge|A|EDGE CASE tag|unchanged > changed, Zig's hand turns the wheel again
measures|A|score card|blank > a score appears
retrain|A|score card|plain > 'model: same as before' is underlined""")
S["P23"] = ("One question sits over the desk, CLEAN CHECK?, and agent work is sorted into a left and a right tray.", """
look|B|agent replies|in one pile over Zig's head > thrown out into a left and a right row
cleanly|A|question sign|blank > CAN A MACHINE CHECK IT?
split|B|two trays|under the desk > come up under the two rows
strict|A|sorting sign|looks like a rule > 'our tip, not OpenAI's rule' is added""")
S["P24"] = ("Left tray, clear rules: format, runs, right order number are ticked one by one by a small script.", """
rules|A|left tray|unnamed > CLEAR RULES
Python|A|script card|blank > a short Python check is typed
format|A|check 1|grey > format ticked
run|A|check 2|grey > code runs ticked
order|A|check 3|grey > order number matched and ticked
Scripted|D|RUNS? plate|empty corner > lands beside the script card""")
S["P25"] = ("Right tray, judgment: an LLM judge marks a summary, an expert's mark is laid next to it and the two are compared.", """
judgment|A|right tray|unnamed > NEEDS JUDGMENT
summary|A|summary sheet|whole > the missing detail is ringed
real|A|reply sheet|looks fine > the unanswered question is ringed
LLM|D|judge puppet|empty desk > a paper LLM judge is lowered in
expert's|B|expert mark|off the desk > laid beside the judge's mark to compare""")
S["P26"] = ("A drawer of old runs opens: about 50 failed traces, each gets a short handwritten label.", """
logs|B|log drawer|shut > pulled open by Zig
traces|A|paper strips|unnamed > TRACES
read|A|top strip|rolled up > unrolled step by step
50|A|failure pile|a few > grows to around 50
labels|A|strips|bare > each gets a short label""")
S["P27"] = ("The score dial shows a number but not a cause; the guide's real line is circled.", """
guide|D|clipping CL03|label pile > real guide clipping lands, cropped to the quote and enlarged for phones
metrics|A|quote in CL03|plain > circled in red
why|A|WHY? note|blank > underlined twice""")
S["P28"] = ("Labelled strips are sorted into buckets: tour scheduling 35%, formatting 10%; Zig works on the taller one first.", """
group|B|two buckets|under the pile > come up and take the labelled strips in
apartment|A|bucket sign|blank > guide's example: apartment leasing
35%|A|tour scheduling bucket|low > fills to 35%
10%|A|formatting bucket|empty > fills to 10%
aim|A|35% bucket|one of two > FIX THIS FIRST arrow points at it, the other fades
guessing|A|dice in the corner|standing > crossed out""")
S["P29"] = ("A small support agent made of paper writes refund emails; the corner reads Illustration.", """
everyday|C|camera|on the buckets > follows Zig to the support desk
Illustration|A|corner label|none > ILLUSTRATION is stamped
support|D|support agent|empty desk > paper agent sits down
refunds|A|reply draft|blank > an order status and refund reply is written""")
S["P30"] = ("Bad replies go into a table: email, order status, expected refund, what went wrong. The checked answer is named ground truth.", """
bad|B|bad replies|on the desk > a table sheet comes up and takes them in
email|A|column 1|blank > customer email
status|A|column 2|blank > real order status
refund|A|column 3|blank > expected refund, checked by hand
note|A|column 4|blank > what went wrong
truth|A|expected refund column|plain > ringed and named GROUND TRUTH""")
S["P31"] = ("The table feeds the grader; the RUNS? gate checks a shipping email for order number, layout and blanks.", """
plug|B|refund table|on the desk > fed into the grader slot
script|A|RUNS? gate|dark > amber
number|A|order number in the shipping email|unchecked > ticked
layout|A|layout of the shipping email|unchecked > ticked
placeholders|A|blank [DATE] in the shipping email|hidden > ringed in red, RUNS? goes red, the known date (shipped Monday) is laid beside it""")
S["P32"] = ("MATCHES? lays the verified answer over the refund reply, exactly as the house outline lay over the render.", """
pass-or-fail|A|letter on the desk|shipping email > swapped for the separate REFUND EMAIL, RUNS? goes green and MATCHES? amber
verified|B|verified answer|beside the reply > laid over it as a green tracing
rendered|A|small house print|put away > flips up next to the refund overlay as the same move
mistake|A|mismatched refund line|plain > red X
repeatable|B|failed reply|on the desk > filed into the test stack""")
S["P33"] = ("A judge puppet stamps PASS on everything, even a broken sheet.", """
says|A|judge's stamp|raised > PASS lands on a broken house sheet
trustworthy|A|judge|trusted > a red question mark is put beside it""")
S["P34"] = ("Many passes and few failures: always saying pass scores 95%, yet zero failures are caught.", """
more|B|test sheets|one pile > laid out, many green and a few red
always|A|judge marks|blank > every sheet gets PASS
95%|A|accuracy dial|0 > swings to 95%
never|A|failures caught counter|waiting > stays at 0 and is ringed""")
S["P35"] = ("The judge goes to school: expert gold set, examples in its prompt, tuning on validation, then a sealed held-out set as the report card.", """
mislead|A|95% dial|impressive > crossed out
gold|D|gold set|bare desk > expert-labelled gold sheets land
examples|A|judge's prompt card|empty > one pass and one fail example land on it
disagreements|A|validation sheets|unchecked > disagreements ringed
tune|A|judge's dial|old setting > turned by Zig
held-out|B|sealed envelope|at the back > carried to the front
never|A|envelope|plain > tagged 'never tuned on'
report|A|report card|sealed > pulled out; the prompt card and the gold sheets are put away""")
S["P36"] = ("Two large dials fill the top half: catches real failures, approves real passes.", """
catches|A|left needle|resting > swings: real failures caught
approves|A|right needle|resting > swings: real passes approved""")
S["P37"] = ("One thing is changed, the same sheets run again, and two result columns are read side by side.", """
ready|B|test stack|on the desk > loaded into the feed slot
prompt|A|PROMPT tag|version A > version B
switch|A|MODEL tag|model 1 > model 2
same|A|red button|up > pressed by Zig, the lamps go amber while the grader runs the same sheets again
changed|A|result column B|blank > ticks and crosses appear
side|A|RUN B column|half filled > complete next to RUN A
best|A|better column|plain > ringed""")
S["P38"] = ("Old failures and passing cases stay in one stack; something that used to pass breaks and is caught, live logs feed new failures in.", """
mix|B|old failures and passes|two piles > the passing pile is pushed onto the failures by Zig
regressions|A|sheet that used to pass|green > turns red and is ringed
continuous|A|red button|up > pressed, RUNS ON EVERY CHANGE lands and the stack goes through
live|B|live strip|outside the machine > pulled in as a new failure
rare|A|rare failure pile|one sheet > tagged RARE
synthetic|A|rare failure pile|one sheet > a few synthetic copies in another colour are added""")
S["P39"] = ("A letter that still says Hi [NAME] slips through all green: missed. Zig tapes up the first gate, RUNS?, the same letter goes through again, and this time RUNS? and the main lamp turn red: caught.", """
change|A|prompt tag|old > new
checks|A|red button|up > pressed by Zig, RUNS?, MATCHES? and the main lamp all turn green on the first pass
miss|B|bad letter with a blank [NAME]|inside the green grader > slips out, [NAME] is ringed and tagged MISSED THIS
refine|A|RUNS? gate|lets the blank [NAME] through > patched with new tape by Zig from the book-stack side
graders|A|RUNS? gate and main lamp, same letter on its second pass|amber > red, a red X lands on [NAME]: caught
data|D|result note|the caught letter > RESPOND WITH DATA / rerun: [NAME] is caught lands, the dice are crossed out""")
S["P40"] = ("The green lamp flickers and turns red; REALITY CHECK.", """
wrong|A|main lamp|green > flickers to red
reality|A|space beside the grader's dial|empty > REALITY CHECK strip is taped up, dial and lamp stay visible""")
S["P41"] = ("A sheet sneaks round the gates through the side and gets a green light; the NO CHEATING? gate is named: reward hacking.", """
guardrail|C|camera|on the grader's left side > eased right so the gate, the main lamp and the robot's corner share the frame
cheat|A|NO CHEATING? gate|unlit > amber, asking
reward|D|space beside the gate|empty > REWARD HACKING board is added
shortcut|B|sneaky sheet|at the top of the machine > carried round the side, past the gates
grader|A|main lamp|red > fooled into green
real|A|sneaky sheet|all done > flipped: TASK NOT done, while the fooled lamp is still green""")
S["P42"] = ("A developer's prototype watches the trajectory; the real post is circled and four tricks are pinned: fake exit, rewritten tests, copied answers, patched validator.", """
Hacker|D|prototype note|only an agent run log on the board > 'one developer's prototype' lands
reward|A|agent run log|plain > a red question mark lands above it
runtime|A|trajectory strip|unmarked > scanned step by step
limitations|A|prototype note|plain > KNOWN LIMITS is added
wrote|D|clipping CL04|note alone > real post clipping lands, cropped to the quote and enlarged for phones, no username
catches|A|quote in CL04|plain > circled in red
sys.exit(0)|A|trick 1|hidden > fake pass exposed
rewriting|A|trick 2|hidden > rewritten test exposed
copying|A|trick 3|hidden > copied answer exposed
validator|A|trick 4|hidden > patched validator exposed""")
S["P43"] = ("PASS is stamped on a broken house: the agent changed the scoring script, not the drawing.", """
pass|A|house sheet|unmarked > PASS
broken|A|same house sheet|looks passed > the roof slides off
edits|A|scoring script marked ILLUSTRATION|original > a line is rewritten by the cheat
green|A|green lamp|just switched on > crossed out""")
S["P44"] = ("No cheating needed: a shortcut gauge looks great while the real air still tangles.", """
backfire|A|narrow gauge|neutral > needle flies to good
surrogate|D|surrogate card|only the gauge > a small stand-in model is put in front of it
exploit|A|crack in the surrogate|hidden > the agent pushes into the crack
improving|A|real air lines|expected to be smooth > still tangled""")
S["P45"] = ("One developer's experience, marked as such; the real comment is circled: instructions help a bit but don't solve it.", """
Another|D|comment note|car table > 'another developer' note lands
single|A|comment note|plain > tagged ONE PERSON'S EXPERIENCE
controlled|A|'controlled study' label|standing > struck out
biggest|A|REWARD HACKING board|plain > ringed as one developer's biggest challenge
wrote|D|clipping CL05|note alone > real comment clipping lands, cropped to the quote and enlarged for phones, no username
Instructions|A|quote in CL05|plain > circled in red
solve|A|paper sign 'don't cheat'|upright > the cheat walks past and it falls""")
S["P46"] = ("The agent may push the API button, but the code behind it is closed in a box, so the straight road is the easy one.", """
isolation|B|cardboard wall|flat > stood up between agent and grader code
API|A|API button|dark > lit on the agent's side
code|A|code behind the wall|visible > covered
honest|B|honest path|littered with crumpled paper > swept clear by Zig
least|A|shortcut line|open > crossed out""")
S["P47"] = ("Two people disagree on a pass; the judge is checked against a human expert, who keeps a seat.", """
disagree|A|one answer sheet|unmarked > one tick and one cross from two people
whose|A|the reply with two verdicts|undecided > a red question mark lands beside it
systematic|A|LLM judge marks|alone > checked one by one
experts|B|human review chair|set down beside Zig > pushed up to the table by Zig, who lets go at once
human|A|human review seat|empty > taken, lamp lit
safeguard|A|final gate|machine only > human sign-off added""")
S["P48"] = ("Start with one sheet: pick a weekly task, save one bad reply, write what it should have said.", """
Start|D|light table|judge marks > cleared, START SMALL lands
recurring|A|weekly task card|blank > one task is ticked
bad|B|one bad reply|off the table > pinned on the light table
should|A|right-hand half of the sheet|blank > the right answer is written by hand
judge|D|judge puppet|no judge > set down at the side
human-labeled|A|judge marks|unchecked > compared with human labels""")
S["P49"] = ("Two questions before you automate; yes goes to the grader, no goes to the human seat.", """
Before|D|question card|empty table > BEFORE YOU AUTOMATE card lands
cleanly|A|question 1|open > grade it cleanly?
shortcuts|A|question 2|open > shortcuts locked?
yes|A|left reply sheet|unlabelled > YES → repeatable grader lands over it
not|B|right reply sheet|beside Zig > pushed towards the human seat by Zig under NO → human seat""")
S["P50"] = ("Back to the opening picture: the same grader, the 3D house and the code, THEORY still on the tag, and three lit questions.", """
Why|C|camera|on the clean corner > walks back to the ASTRA tag and the open sheet
3D|A|3D and CODE headings|plain > underlined in red
hasn't|A|OpenAI note|put away > pinned back up
theory|A|THEORY strip|faded ring > ringed
agent|B|reply sheet|on the support desk > laid beside the house sheet
desk|D|three question cards|clear desk > three cards stand beside the machine and the button is pressed
run|A|RUNS? gate and DID IT RUN? card|unlit > gate green, card highlighted yellow
match|A|MATCHES? gate and DID IT MATCH? card|unlit > gate green, card highlighted yellow
cheat|A|NO CHEATING? gate and COULD IT CHEAT? card|unlit > gate and main lamp green, card highlighted yellow, no ticks""")

DEVICE = dict(
    category="principle", device="paper_machine", variant="sieve_stack",
    opening_layout="one thick cardboard AUTO-GRADER stands on a warm-paper desk between a book stack feed table and an open practice sheet: Zig pushes a sheet with a tilted roofless 3D house into the slot, rollers turn, beams scan, RUNS? goes green, MATCHES? goes red, a stamp drops and the sheet is spat back; he redraws it and the second pass turns the big lamp green; the same sheet flies right, opens into a 3D scene and its code beside a GPT-6.3 ASTRA tag marked THEORY, and a mint third gate NO CHEATING? is taped on live",
    art_rules="machine, sheets, editor, tags and tickets are HTML/CSS rendered at 2x by headless Chrome with warm-black 5-8px broken pen outlines, corrugated edges, seam tape and screws (no PIL-drawn UI, no uniform icon strokes); 3D house is a real projected scene labelled Illustration; OpenAI shown only with its classic white icon and THEORY beside it; web evidence only as clippings CL01-CL05; Permanent Marker with #FFD23F swipes for display words, Kalam 700 for notes, Caveat captions; rings, strikes, ticks and arrows are paperkit hand-drawn paths; clippings are cropped in frame to the quoted words only, original pixels re-wrapped into short lines with text set at 44px or larger on a 1080p frame, one ring round the whole quote; the machine starts only when a hand presses the red button, and the side lever moves only while a hand grips its knob through the whole stroke; a green lamp and YES always mean pass; nothing is pre-drawn as an empty frame, dashed slot or faint outline",
    terrain_note="one continuous desk around a single machine: feed table and books on the left, the grader in the middle, the open sheet and light table to its right, then the car table, the clipping board and the support desk, and the walk returns to the grader for the cheat gate and the ending. Differs from ep13's score sheet, ep14's construction site with paper tracks and ep15's subway map with a black terminal: nothing here is a row of stops, every station feeds or repairs the same three-gate machine.")


def norm(s):
    return re.sub(r"^[^\w$]+|[^\w%)]+$", "", s.replace("’", "'")).lower()


def build():
    words = [w for s in json.loads((EP / "data/captions.json").read_text())["sentences"] for l in s["lines"] for w in l]
    text = (EP / "script.en.md").read_text()
    paras = re.findall(r"## (P\d+)\n.*?```text\n(.*?)\n```", text, re.S)
    assert len(paras) == 50 and set(S) == {p for p, _ in paras}
    i, spans = 0, {}
    for p, body in paras:
        n = len(body.split())
        spans[p] = words[i:i + n]
        assert norm(spans[p][0]["text"]) == norm(body.split()[0]) and norm(spans[p][-1]["text"]) == norm(body.split()[-1]), (p, spans[p][0], spans[p][-1])
        i += n
    assert i == len(words), (i, len(words))
    beats, miss = [], []
    for p, (mute, rows) in S.items():
        last = -1
        for row in rows.strip().splitlines():
            anchor, cls, target, change = row.split("|")
            before, after = change.split(" > ")
            if anchor[0] == "=":
                t, trig = float(anchor[1:]), f"{p}:build_scene.T@{anchor[1:]}"
            else:
                hit = next((k for k, w in enumerate(spans[p]) if k > last and norm(w["text"]) == norm(anchor)), None)
                if hit is None:
                    miss.append((p, anchor))
                    continue
                last = hit
                t, trig = max(0, spans[p][hit]["start"] - .12), f"{p}:{anchor}-0.12"
            beats.append(dict(para=p, start_sec=round(t, 3), end_sec=round(t + .6, 3), trigger=trig, target=target, before_state=before, after_state=after,
                              change_class_expected=CLS[cls], mute_reading=mute))
    assert not miss, miss
    end = words[-1]["end"]
    pano = "Pull-out: the whole desk, every station spread around the one grader with three green lamps; the camera keeps drifting back slowly until the outro."
    beats.append(dict(para="PANO", start_sec=round(end - .25, 3), end_sec=round(end + 1.65, 3), trigger="last word-0.25", target="camera", before_state="on the grader", after_state="the whole desk is in view", change_class_expected="C_pan", mute_reading=pano))
    o = end + 3.2
    for k, (n, dt) in enumerate((("like", 0), ("share", .58), ("save", 1.14), ("sub", 1.78))):
        beats.append(dict(para="OUTRO", start_sec=round(o + 2.2 + dt, 3), end_sec=round(o + 2.7 + dt, 3), trigger=f"outro:{n}", target=f"{n} button in the channel outro", before_state="button off", after_state="button switches on with a burst",
                          change_class_expected="A_state", mute_reading="EXEMPT: fixed channel outro; Zig jumps to the foreground and presses like / share / subscribe."))
    beats.sort(key=lambda b: b["start_sec"])
    beats = [dict(id=f"B{k:03d}", **b) for k, b in enumerate(beats, 1)]
    return dict(schema="studio_b.storyboard.v1", episode_slug=SLUG, ticket=201, revision=4, visual_device=DEVICE, duration_sec=json.loads((EP / "data/route.json").read_text())["duration"], sample_seconds=40.5,
                production_models=["claude-opus-5-5"], data_dir=str(EP / "data"), beats=beats)


if __name__ == "__main__":
    sb = build()
    (RUN / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1) + "\n")
    n, wins = {}, {}
    for b in sb["beats"]:
        c = b["change_class_expected"][0]
        n[c] = n.get(c, 0) + 1
        wins.setdefault(int(b["start_sec"] // 10), dict(A=0, B=0, C=0, D=0))[c] += 1
    print("拍数", len(sb["beats"]), n, "片长", sb["duration_sec"])
    for k in range(int(sb["duration_sec"] // 10) + 1):
        w = wins.get(k, dict(A=0, B=0, C=0, D=0))
        print(f"| {k * 10}–{k * 10 + 10} | {w['A']} | {w['B']} | {w['C']} | {w['D']} | {'是' if w['A'] + w['B'] else '否'} |")
