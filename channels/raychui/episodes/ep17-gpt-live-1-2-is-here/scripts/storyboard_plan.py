"""第 17 期分镜计划（唯一源）：一张「装书架的工作台手帐」，贯穿实物 = 半装好的书架 + 手机支架 + 两栏记分卡。

每拍：(段号, 段内位置 0–1, 分类, 触发, 作用对象 id, 之前, 之后, how)
段号按 v2 定稿（36 段）。时间由 build_storyboard.py 按逐词时间表换算。
"""

VISUAL_DEVICE = dict(
    category="hot",
    device="scoreboard_rewrite",
    variant="assembly_scorecard",
    opening_layout="half-built flat-pack shelf on a kraft workbench page, phone on a stand filming it, blank two-column scorecard pinned at right",
    terrain_note="one continuous workbench page read left to right in two rows: assembly corner -> duplex lanes -> use-case scorecard -> evidence board -> cold-water corner -> two-question checklist -> finished shelf",
)

UNITS = [
    ("U1", range(1, 5), "A phone propped on a box of shelf parts cuts in mid-sentence; the old label 'ChatGPT with eyes' is struck out and replaced with 'timing'."),
    ("U2", range(5, 11), "Walkie-talkie turns versus a phone call's overlapping voices; a third lane adds video frames, then a fork hands hard thinking to a bigger model."),
    ("U3", range(11, 17), "Back on the shelf: typed questions are crossed out because the camera just looks; use cases pile onto the EARNS IT column."),
    ("U4", range(17, 25), "Outside proof is pinned up (squats, gaming, Be My Eyes), then OpenAI's own scores get a 'their own scoreboard' stamp."),
    ("U5", range(25, 32), "OpenAI's own warning list gets three red circles; loose screws, tiny print, silence and the camera frame pile onto DON'T COUNT ON IT."),
    ("U6", range(32, 37), "Two yes/no questions get ticked, the video icon is circled, and the shelf is finished with the screws checked by hand."),
]

A, B, C, D = "A_state", "B_spatial", "C_pan", "D_swap"

BEATS = [
    # P01 hook
    (1, 0.02, A, "Zig lifts the side panel", "shelf-panel", "panel lying flat beside the box", "panel held up in Zig's hand", "移位"),
    (1, 0.35, A, "word 'cuts in'", "phone-bubble", "phone screen shows only the live camera view", "speech bubble 'Hold on - that side panel is backwards' pops from the phone", "弹出"),
    (1, 0.55, A, "word 'backwards'", "shelf-panel", "panel upside down", "Zig flips the panel the right way up", "换图"),
    (1, 0.85, A, "words 'listening, watching, and talking'", "phone-senses", "three sense marks on the phone are pale", "ear, eye and mouth marks light up together", "圈出"),
    # P02
    (2, 0.05, D, "name 'GPT-Live 1.2'", "clip-oa-title", "empty paper under the phone", "OpenAI launch-post headline clipping taped under the phone", "滑入"),
    (2, 0.30, A, "words 'December 18'", "clip-oa-title", "headline unmarked", "red pen underlines 'full-duplex video' and writes Dec 18", "画出"),
    (2, 0.70, A, "words 'share your phone screen'", "phone-screen", "phone shows camera view", "phone screen toggles to a shared-screen view and back", "换图"),
    # P03
    (3, 0.10, A, "words 'ChatGPT with eyes'", "note-eyes", "blank sticky note on the phone stand", "note reads 'ChatGPT with eyes'", "擦出"),
    (3, 0.45, A, "words 'aren't the important change'", "note-eyes", "note unmarked", "red pen strikes through 'with eyes'", "划掉"),
    (3, 0.70, A, "word 'timing'", "note-eyes", "struck note", "'TIMING' written beside the strike", "擦出"),
    # P04 roadmap
    (4, 0.10, A, "word 'plan'", "roadmap", "manual page step boxes empty", "step 1 'what full-duplex means' written", "擦出"),
    (4, 0.45, A, "words 'earns its place'", "roadmap", "step 2 empty", "steps 2 and 3 written", "擦出"),
    (4, 0.85, A, "words 'quick test'", "roadmap", "step 4 empty", "step 4 written, Zig ticks step 1 box", "画出"),
    # P05 walkie-talkie
    (5, 0.05, B, "Zig walks to the lanes", "zig", "Zig at the shelf", "Zig beside the walkie-talkie lane", "移位"),
    (5, 0.35, A, "word 'press'", "lane-walkie", "lane empty", "orange 'YOU' block fills the first slot", "擦出"),
    (5, 0.65, A, "words 'only then can the other side answer'", "lane-walkie", "second slot empty", "blue 'AI' block fills only after the orange one ends", "擦出"),
    (5, 0.90, A, "word 'single direction'", "lane-walkie", "lane unlabelled", "arrow drawn pointing one way, label 'taking turns'", "画出"),
    # P06 phone call
    (6, 0.15, A, "words 'phone call'", "lane-call", "second lane empty", "two overlapping voice waves draw at the same time", "画出"),
    (6, 0.55, A, "word 'mm-hmm'", "lane-call", "AI wave plain", "small 'mm-hmm' tick appears inside the speaker's wave", "弹出"),
    (6, 0.90, A, "word 'full-duplex'", "lane-call", "lane unlabelled", "label 'full-duplex' stamped", "盖住"),
    # P07
    (7, 0.20, A, "words 'earlier GPT-Live'", "lane-call", "lane label plain", "'GPT-Live 1' tag clipped to the voice lane", "弹出"),
    (7, 0.70, A, "words 'live video'", "lane-video", "third lane empty", "film-strip frames draw along a third lane under the voices", "画出"),
    # P08 friend
    (8, 0.10, A, "words 'video call with a friend'", "phone-screen", "phone shows shelf panel", "phone view shows two hands holding a screw", "换图"),
    (8, 0.75, A, "words 'stop, wrong screw'", "phone-bubble", "no bubble", "bubble 'stop - wrong screw' cuts in before the hand finishes", "弹出"),
    # P09 under the hood
    (9, 0.05, D, "words 'according to OpenAI'", "clip-oa-hood", "empty paper", "OpenAI paragraph clipping pinned", "滑入"),
    (9, 0.30, A, "words 'speech and the frames'", "pipe", "pipe empty", "speech dots and frame squares flow into the LIVE MODEL box", "画出"),
    (9, 0.75, A, "words 'hand a harder reasoning job'", "pipe", "single path", "fork arrow carries a heavy card to the FRONTIER MODEL box", "画出"),
    (9, 0.90, A, "word 'decides'", "clip-oa-hood", "clipping unmarked", "red circle on 'when to speak or when to delegate'", "圈出"),
    # P10 anchor
    (10, 0.20, A, "word 'assistant'", "stamp-assist", "lane-walkie unmarked", "'ASSISTANT' stamp on the walkie lane", "盖住"),
    (10, 0.70, A, "word 'coach'", "stamp-coach", "lane-call unmarked", "'COACH' stamp on the call lane", "盖住"),
    # P11 back to shelf
    (11, 0.05, B, "words 'Back to the shelf'", "zig", "Zig at the lanes", "Zig walks back to the shelf corner", "移位"),
    (11, 0.55, A, "words 'OpenAI's own example'", "clip-oa-intro", "clipping unmarked", "red circle on 'point your camera at furniture'", "圈出"),
    (11, 0.90, A, "word 'each step'", "shelf", "shelf has one side", "second shelf board clicks into place", "换图"),
    # P12 typing
    (12, 0.10, A, "words 'regular chatbot'", "chat-box", "empty typing box", "typed questions appear: Which panel? Which hole?", "擦出"),
    (12, 0.70, A, "words 'describing step disappears'", "chat-box", "typed questions", "red pen strikes all three typed questions", "划掉"),
    (12, 0.92, A, "words 'It just looks'", "phone-senses", "eye mark normal", "eye mark circled on the phone", "圈出"),
    # P13 use cases
    (13, 0.05, B, "Zig walks to the scorecard", "zig", "Zig at the shelf", "Zig at the scorecard", "移位"),
    (13, 0.25, A, "words 'dishwasher, flat tire, recipe'", "score-earns", "EARNS IT column empty", "three sticky notes slapped into EARNS IT", "滑入"),
    (13, 0.65, A, "words 'yoga session'", "score-earns", "three notes", "fourth note 'yoga form' added, form line wobbles then corrects", "滑入"),
    (13, 0.92, A, "words 'translate as you look'", "score-earns", "four notes", "fifth note 'menus & signs' added", "滑入"),
    # P14 screen share
    (14, 0.15, A, "words 'Screen sharing'", "phone-screen", "phone camera view", "phone shows a shared car insurance form (Illustration)", "换图"),
    (14, 0.70, A, "words 'hunt for a setting'", "phone-screen", "form view", "a settings toggle gets circled on the shared screen", "圈出"),
    # P15 subscribe
    (15, 0.30, A, "word 'subscribe'", "sub-sticker", "corner bare", "small subscribe sticker presses on at the corner", "弹出"),
    # P16 X squats
    (16, 0.10, D, "words 'On X, a creator'", "clip-x-squats", "evidence board empty", "X post clipping pinned on the board", "滑入"),
    (16, 0.45, A, "words 'threw in a lunge'", "clip-x-squats", "post unmarked", "red circle around 'threw in a lunge'", "圈出"),
    (16, 0.85, A, "words 'count fingers, teach guitar'", "list-squats", "blank margin", "hand list of five tries written beside the post", "擦出"),
    # P17 pattern
    (17, 0.30, A, "words 'something you can see'", "list-squats", "list plain", "eye mark drawn next to every line", "画出"),
    (17, 0.80, A, "words 'in the moment'", "list-squats", "list unmarked", "bracket 'feedback NOW' drawn over the list", "画出"),
    # P18 HN gaming
    (18, 0.10, D, "words 'Hacker News'", "clip-hn", "board right side empty", "Hacker News comment clipping pinned", "滑入"),
    (18, 0.50, A, "words 'proper gaming companion'", "clip-hn", "comment unmarked", "red circle on 'proper gaming companion'", "圈出"),
    (18, 0.85, A, "words 'take over the controller'", "controller", "controller doodle idle", "controller doodle buttons press by themselves", "序列帧"),
    # P19 Be My Eyes
    (19, 0.05, B, "Zig walks to the quote", "zig", "Zig by the HN clipping", "Zig next to the Be My Eyes quote", "移位"),
    (19, 0.20, D, "words 'Be My Eyes'", "clip-oa-danielle", "space under board empty", "user quote clipping taped up", "滑入"),
    (19, 0.45, A, "words 'lighter smoky eye'", "clip-oa-danielle", "quote unmarked", "red underline on 'walked me through a lighter smoky eye'", "画出"),
    (19, 0.70, A, "word 'speed'", "note-speed", "margin bare", "note 'SPEED' with a stopwatch doodle", "擦出"),
    (19, 0.92, A, "words 'taxi pulls up'", "list-bme", "small list empty", "homework / outfit / taxi ticks written", "擦出"),
    # P20 benchmarks
    (20, 0.10, B, "Zig walks to the scoreboard", "zig", "Zig at the quote", "Zig at the numbers board", "移位"),
    (20, 0.35, A, "words '4 out of 5 video'", "board-video", "score box empty", "'4 / 5' written large in marker", "擦出"),
    (20, 0.60, A, "words '4 out of 5 voice'", "board-voice", "second box empty", "second '4 / 5' written", "擦出"),
    (20, 0.85, A, "words 'keeping the score'", "board-stamp", "boxes unmarked", "'THEIR OWN SCOREBOARD' stamp across both boxes", "盖住"),
    # P21 customers
    (21, 0.30, A, "words '79 of 80'", "bar-hubspot", "bar empty", "bar fills to 79 of 80", "长大"),
    (21, 0.60, A, "words '94%'", "bar-sable", "bar empty", "bar fills to 94%", "长大"),
    (21, 0.90, A, "words 'highlight reel'", "board-reel", "bars unlabelled", "film-reel tag 'HIGHLIGHT REEL' clipped over both bars", "盖住"),
    # P22 developers
    (22, 0.25, A, "words 'right cables on a new router'", "dev-router", "router doodle unplugged", "cable doodle plugs into the router", "画出"),
    (22, 0.75, A, "words 'Turn it up'", "dial", "eagerness dial at middle", "dial needle swings to high then back to low", "移位"),
    # P23 who gets it
    (23, 0.20, D, "words 'who actually gets this'", "clip-oa-plans", "empty paper", "plans paragraph clipping pinned", "滑入"),
    (23, 0.45, A, "words 'Plus, Pro, Business, and Enterprise'", "clip-oa-plans", "unmarked", "red bracket on the paid tiers", "画出"),
    (23, 0.70, A, "words 'Free and Go'", "clip-oa-plans", "bracketed", "second bracket 'Quip' on Free and Go", "画出"),
    (23, 0.92, A, "words '41 voices across 11 languages'", "note-voices", "margin bare", "'41 voices / 11 languages' note", "擦出"),
    # P24 anchor
    (24, 0.40, A, "words 'act now'", "score-earns", "EARNS IT header plain", "EARNS IT header circled green", "圈出"),
    # P25 cold water
    (25, 0.05, B, "words 'Quick reality check'", "zig", "Zig at the numbers board", "Zig jumps down to the cold-water corner", "移位"),
    (25, 0.25, D, "words 'launch post lists'", "clip-oa-limits", "empty paper", "OpenAI limitations paragraph pinned", "滑入"),
    (25, 0.55, A, "words 'miss quick movements'", "clip-oa-limits", "unmarked", "circle 1 on 'missing quick movements'", "圈出"),
    (25, 0.75, A, "words 'misread small text'", "clip-oa-limits", "one circle", "circle 2 on 'misreading small text'", "圈出"),
    (25, 0.92, A, "words 'step you actually skipped'", "clip-oa-limits", "two circles", "circle 3 on 'claiming you completed a step you actually skipped'", "圈出"),
    # P26 screws
    (26, 0.30, A, "words 'never tightened the screws'", "shelf-mini", "mini shelf steady", "loose screw pops out and the shelf wobbles", "序列帧"),
    (26, 0.85, A, "words 'real money'", "note-money", "margin bare", "red '$' warning note pinned", "弹出"),
    # P27 small text
    (27, 0.20, A, "words 'Medicine labels, serial numbers'", "magnifier", "tiny label unreadable", "magnifier slides over the label, text still blurred", "移位"),
    (27, 0.85, A, "words 'model can slip'", "score-dont", "DON'T COUNT ON IT empty", "'tiny print' note moves into DON'T COUNT ON IT", "移位"),
    # P28 mhm
    (28, 0.10, D, "words 'On X, a user wrote'", "clip-x-mhm", "empty paper", "X post clipping pinned", "滑入"),
    (28, 0.40, A, "word 'mhm'", "bubble-mhm", "no bubble", "'mhm...' bubble then three empty dots", "弹出"),
    (28, 0.65, A, "words 'a couple of days before this release'", "clip-x-mhm", "post undated", "red note 'Dec 16 - older model' clipped on", "画出"),
    (28, 0.92, A, "words 'wrong moment'", "score-dont", "one note", "'bad timing' note moves into DON'T COUNT ON IT", "移位"),
    # P29 camera
    (29, 0.20, A, "words 'camera is only active'", "phone-screen", "camera off", "camera switches on, red recording dot", "换图"),
    (29, 0.60, A, "words 'Whatever is in the frame'", "frame-bracket", "kitchen doodle unframed", "camera frame brackets snap around the kitchen doodle", "画出"),
    (29, 0.90, A, "words 'person walking behind you'", "frame-bracket", "frame holds kitchen", "mail and a passer-by doodle get circled inside the frame", "圈出"),
    # P30 interruption
    (30, 0.40, A, "words 'jump in when you just want to think'", "zig-think", "thought cloud calm", "phone bubble pokes into Zig's thought cloud", "移位"),
    (30, 0.90, A, "words 'when to stay quiet'", "dial", "dial at high", "dial turned down, bubble shrinks", "缩小"),
    # P31 skip list
    (31, 0.40, A, "words 'precise answer on the first attempt'", "score-dont", "two notes", "'precise first try' and 'on camera' notes join DON'T COUNT ON IT", "移位"),
    (31, 0.90, A, "words 'its own mistakes'", "score-stamp", "columns unmarked", "red stamp 'CHECK IT' on the DON'T column", "盖住"),
    # P32 test questions
    (32, 0.05, B, "Zig walks to the checklist", "zig", "Zig at cold-water corner", "Zig at the two-question card", "移位"),
    (32, 0.50, A, "words 'watch over my shoulder'", "q-card", "box 1 empty", "question 1 written with an empty box", "擦出"),
    (32, 0.90, A, "words 'notice immediately'", "q-card", "box 2 empty", "question 2 written with an empty box", "擦出"),
    # P33 go ahead
    (33, 0.10, A, "words 'both answers are yes'", "q-card", "two empty boxes", "both boxes ticked", "画出"),
    (33, 0.45, A, "words 'video icon in the top right'", "phone-ui", "phone UI plain", "video icon in the top right circled (Illustration)", "圈出"),
    (33, 0.75, A, "words 'Share screen'", "phone-ui", "menu closed", "plus menu opens, 'Share screen' circled", "换图"),
    # P34 callback
    (34, 0.10, B, "words 'Back to that shelf'", "zig", "Zig at the checklist", "Zig walks back to the shelf", "移位"),
    (34, 0.50, A, "words 'flipped panel'", "shelf", "shelf missing top", "top board placed, shelf complete", "换图"),
    (34, 0.90, A, "words 'checking the screws yourself'", "shelf", "screws plain", "Zig taps each screw, green ticks appear", "画出"),
    # P35
    (35, 0.30, A, "words 'ChatGPT with eyes'", "note-eyes", "struck note", "note circled again", "圈出"),
    (35, 0.80, A, "word 'timing'", "note-eyes", "note with TIMING", "TIMING underlined twice", "画出"),
    # P36 close
    (36, 0.50, C, "words 'still your job'", "camera", "close on the shelf", "camera pulls back to the whole workbench page", "移位"),
]
