"""第 17 期口播稿唯一源：逐段逐句写英文，并给每句标证据归类。

build_script.py 读这里，生成 voiceover.txt（制作线逐字读取）与 claim_map.json。
行标记：
  n                    非事实句（过渡、提问、比喻、情景）
  f:S01/C34            有出处的事实
  j:S01/C55:2          技术判断，最后一项是 counterexamples 下标
数字自动从句中抽取，按 NUM 表找到对应 claim（同一句多处同值按顺序取）。
"""

# 句中每个数字 token -> 依次可用的 (source_id, claim_id)
NUM = {
    "1.2": ["S01/C31", "S01/C32", "S01/C37", "S01/C39", "S01/C42", "S01/C46", "S01/C55", "S01/C56",
            "S01/C80", "S01/C88", "S01/C101", "S01/C125", "S01/C126", "S01/C129", "S03/C381", "S04/C572"],
    "4": ["S01/C55", "S01/C56"], "5": ["S01/C55", "S01/C56"],
    "79": ["S01/C88"], "80": ["S01/C88"], "94%": ["S01/C91"],
    "15": ["S01/C41"], "41": ["S01/C41"], "11": ["S01/C41"],
}

H1 = "B1_hook"
H2 = "B2_intuition"
H3 = "B3_spine"
H4 = "B4_cold_water"
H5 = "B5_minimum_step"
H6 = "B6_callback"

PARAS = [
    # ---------------- B1 hook ----------------
    (H1, "开场情景：手机靠在一箱板材上，说到一半被它插话纠正。语气轻快，像在讲朋友家刚发生的事。", [
        ("You prop your phone against a box of shelf parts and start talking.", ["n"]),
        ("Mid-sentence, it cuts in: hold on, that side panel is backwards.", ["n"]),
        ("You didn't tap a thing.", ["n"]),
        ("It was listening, watching, and talking at once.", ["f:S01/C32"]),
    ]),
    (H1, "揭牌主角：15 秒内说出 GPT-Live 1.2，交代能看摄像头和屏幕。", [
        ("That's GPT-Live 1.2.", ["f:S01/C31"]),
        ("It's the new voice model OpenAI released inside ChatGPT, on December 18.", ["f:S01/C31", "#18=S01/C18"]),
        ("Point your camera at something, or share your phone's screen, and it discusses whatever it sees, in real time.",
         ["f:S01/C36", "f:S01/C66"]),
    ]),
    (H1, "唱反调：大家说它是长了眼睛的 ChatGPT，真正的变化是插话时机。", [
        ("It's tempting to describe this as ChatGPT with eyes.", ["n"]),
        ("But the eyes?", ["n"]),
        ("They aren't the important change.", ["n"]),
        ("The important change is timing.", ["n"]),
        ("It can decide to speak while you're still in mid-sentence.", ["f:S01/C48"]),
        ("And that cuts both ways.", ["n"]),
    ]),
    (H1, "路线图：先讲原理，再看真实用法，再泼冷水，最后给一个上手前的小测试。", [
        ("So here's the plan: what full-duplex really means, where live video earns its place, the mistakes OpenAI itself warns about, and a quick test to run before you turn the camera on.", ["n"]),
    ]),
    # ---------------- B2 intuition ----------------
    (H2, "先降压，用对讲机讲轮流说话。慢一点，让画面里的按键动作跟上。", [
        ("Don't let the word full-duplex scare you.", ["n"]),
        ("Think about a walkie-talkie.", ["n"]),
        ("You press the button, you talk, you let go, and only then can the other side answer.", ["n"]),
        ("Everybody takes turns, and the line only carries a single direction at a time.", ["n"]),
    ]),
    (H2, "再讲打电话：两边能同时出声，这就是全双工。", [
        ("A phone call works differently.", ["n"]),
        ("Both people can talk simultaneously.", ["n"]),
        ("You can murmur mm-hmm while the other person is still speaking, and they'll hear it and adjust.", ["n"]),
        ("That's full-duplex.", ["n"]),
    ]),
    (H2, "接上官方说法：上一代 GPT-Live 先把这套做进语音，1.2 再把它扩到视频。", [
        ("OpenAI's earlier GPT-Live model brought that phone-call style to voice.", ["f:S01/C45"]),
        ("It could listen and speak, at the same time.", ["f:S01/C45"]),
        ("Now, GPT-Live 1.2 extends the same design to live video.", ["f:S01/C46"]),
    ]),
    (H2, "生活比喻升级：一个会修东西、能看见你双手的朋友在视频通话里。", [
        ("So picture a video call with a friend, someone who's genuinely handy with repairs.", ["n"]),
        ("They can see your hands.", ["n"]),
        ("They can hear you thinking out loud.", ["n"]),
        ("And they don't politely wait for you to finish.", ["n"]),
        ("They interrupt: stop.", ["n"]),
        ("Wrong screw.", ["n"]),
    ]),
    (H2, "揭开内部：持续接收语音和画面帧，同时决定何时开口、何时把难题转给更大的模型。", [
        ("Here's what's happening under the hood, according to OpenAI.", ["n"]),
        ("During a voice conversation, the model keeps taking in your speech and the frames from your camera or your shared screen.",
         ["f:S01/C47"]),
        ("At the same time, it decides when to speak, and when to hand a harder reasoning job to OpenAI's bigger frontier models.",
         ["f:S01/C48"]),
    ]),
    (H2, "小结锚句：轮流说话像对讲，能插话才像教练。", [
        ("Taking turns makes it an assistant.", ["j:S01/C71:2"]),
        ("Cutting in makes it a coach.", ["j:S01/C71:2"]),
    ]),
    # ---------------- B3 spine ----------------
    (H3, "回到主案例：官方原例就是组装家具。", [
        ("Back to the shelf.", ["n"]),
        ("This is OpenAI's own example.", ["n"]),
        ("Point your camera at furniture you're assembling, and get live updates during each step of the process.",
         ["f:S01/C34"]),
    ]),
    (H3, "追问为什么值得：打字要先描述问题，视频把描述这一步省掉了。", [
        ("So why does that matter?", ["n"]),
        ("With a regular chatbot, you'd have to describe the problem first.", ["n"]),
        ("Which panel?", ["n"]),
        ("Which hole?", ["n"]),
        ("Upside down compared to what?", ["n"]),
        ("With live video, the describing step disappears.", ["j:S01/C69:2"]),
        ("It just looks.", ["n"]),
    ]),
    (H3, "同类官方用例压成一段：洗碗机、爆胎、菜谱、瑜伽、出国看菜单。都回到“它在看”。", [
        ("OpenAI's other examples follow the same pattern.", ["f:S01/C68"]),
        ("A broken dishwasher.", ["f:S01/C68"]),
        ("A flat tire.", ["f:S01/C68"]),
        ("A new recipe.", ["f:S01/C68"]),
        ("Because it's watching the whole time, it can even react the moment your form starts to slip, in a hard yoga session.",
         ["f:S01/C72"]),
        ("And abroad?", ["n"]),
        ("Point it at a menu, or a street sign, in a language you don't speak.", ["f:S01/C74"]),
        ("It can translate as you look.", ["f:S01/C74"]),
    ]),
    (H3, "屏幕共享：对新手可能最实用，保险表单、找不到的手机设置。", [
        ("Screen sharing gets less attention.", ["n"]),
        ("But for beginners, it might be the more useful feature.", ["j:S01/C77:2"]),
        ("You can share your phone screen while you're completing a car insurance form, or searching for a setting in an unfamiliar application, and talk everything through as you go.",
         ["f:S01/C36", "f:S01/C77"]),
    ]),
    (H3, "订阅句（S3 原句），放在约三成五处。", [
        ("That's the setup, and the good part is next.", ["n"]),
        ("If you like breakdowns like this, subscribe.", ["n"]),
    ]),
    (H3, "转到官方以外的真实用法：X 上的创作者让它当深蹲教练，还故意换成弓步看它能不能发现。", [
        ("So, what happens outside an official launch post?", ["n"]),
        ("On X, a creator let GPT-Live 1.2 coach their squats, then deliberately threw in a lunge to see whether it would notice the switch.",
         ["f:S03/C381"]),
        ("They also had it count fingers, teach guitar, walk them through drawing a horse, and commentate a Bears game.",
         ["f:S03/C382"]),
    ]),
    (H3, "从清单里读出规律：都是看得见、当下反馈更值钱的事。", [
        ("Look at that list for a second.", ["n"]),
        ("Every item is something you can see, and something where feedback in the moment is worth more than feedback afterward.",
         ["j:S03/C382:2"]),
    ]),
    (H3, "开发者一侧：Hacker News 网友把它接进自制游戏助手，能看完整视频流，还能接管手柄。", [
        ("Developers are pushing it further.", ["n"]),
        ("A commenter on Hacker News hooked GPT-Live 1.2 into a homemade gaming setup and called it a proper gaming companion.",
         ["f:S04/C572"]),
        ("It gets the full video stream, it can be summoned anytime, and it can even take over the controller to farm an item or walk the character back to town.",
         ["f:S04/C572"]),
    ]),
    (H3, "最打动人的例子：Be My Eyes 视障用户第一次自己画眼妆。语气放慢、放暖。", [
        ("The most moving example comes from Be My Eyes, an app for people who are blind or have low vision.",
         ["f:S01/C102"]),
        ("In OpenAI's post, a Be My Eyes user named Danielle says live video walked them through a lighter smoky eye, with a brand new selection of eyeshadow colors.",
         ["f:S01/C107", "f:S01/C108"]),
        ("It advised them on very light product placement and made sure the look was symmetrical.", ["f:S01/C109"]),
        ("Danielle's point was speed.", ["n"]),
        ("As Danielle put it, no model before could react quickly enough to do that.", ["f:S01/C110"]),
        ("The app's CEO points to smaller moments too, like helping a parent work through homework with their child, or letting someone know when their taxi pulls up.",
         ["f:S01/C105"]),
    ]),
    (H3, "官方数字：自家评测 5 项视频基准里 4 项领先或打平，语音也是 4/5。马上提醒这是自评。", [
        ("Now the numbers OpenAI puts up front.", ["n"]),
        ("On OpenAI's own scoreboard, GPT-Live 1.2 scored higher than or tied every other model it evaluated on 4 out of 5 video benchmarks.",
         ["f:S01/C55"]),
        ("On voice, it scored higher than every other model on 4 out of 5 voice benchmarks.", ["f:S01/C56"]),
        ("That's OpenAI picking the benchmarks and keeping the score.", ["n"]),
        ("Useful as a signal, not a verdict.", ["j:S01/C55:2"]),
    ]),
    (H3, "客户故事：HubSpot 80 次口头请求转办 79 次，Sable 点击时机 94%。提醒这是发布会精选。", [
        ("The customer stories work the same way.", ["n"]),
        ("HubSpot told OpenAI that GPT-Live 1.2 handed off 79 of 80 spoken requests to its Breeze assistant for action in the CRM.",
         ["f:S01/C88"]),
        ("Sable said that in its early tests, its AI employee, Aidan, timed live browser clicks right 94% of the time.", ["f:S01/C91"]),
        ("Those are companies chosen for a launch post.", ["n"]),
        ("Treat them as the highlight reel.", ["j:S01/C88:2"]),
    ]),
    (H3, "开发者用例：路由器接线客服、跟着共享屏幕教做第一个仪表盘；speech eagerness 调快调慢。", [
        ("OpenAI's developer examples are refreshingly practical.", ["n"]),
        ("An agent could guide a customer through connecting the right cables on a new router, or follow a shared screen and walk someone through building their first dashboard.",
         ["f:S01/C81"]),
        ("Developers also get a new speech eagerness setting.", ["f:S01/C82"]),
        ("Turn it up for quicker back-and-forth, or turn it down to give people more time to pause and think.",
         ["f:S01/C83"]),
    ]),
    (H3, "谁能用：付费档默认、iOS 和 Android 有视频与共享屏幕；免费档是 Quip；开发者有 speech eagerness。", [
        ("So who actually gets this?", ["n"]),
        ("It's now the default voice model for Plus, Pro, Business, and Enterprise users.", ["f:S01/C37"]),
        ("That includes live video and screen sharing, on iOS and Android.", ["f:S01/C37"]),
        ("Free and Go users get a separate default model, called GPT-Live 1.2 Quip.", ["f:S01/C39"]),
        ("Developers can build with it in the OpenAI API.", ["f:S01/C129"]),
        ("And there are 15 new voices, for a total of 41 voices, across 11 languages in ChatGPT.", ["f:S01/C41"]),
    ]),
    (H3, "主干锚句。", [
        ("So, where does it really shine?", ["n"]),
        ("Whenever you can actually see the problem, and you need to act immediately.", ["j:S01/C33:2"]),
    ]),
    # ---------------- B4 cold water ----------------
    (H4, "泼冷水开刀：官方自己列出的三种出错。逐项放慢。", [
        ("Quick reality check.", ["n"]),
        ("OpenAI's own launch post lists how live video can go wrong.", ["f:S01/C131"]),
        ("The model may miss quick movements, misread small text, or claim you completed a step you actually skipped.",
         ["f:S01/C131"]),
    ]),
    (H4, "把第三条放回书架案例：它说这步做完了，其实螺丝没拧。", [
        ("Think about that last part for a moment.", ["n"]),
        ("On the shelf, that's the AI telling you a step is done when you never tightened the screws.", ["n"]),
        ("For furniture, that's annoying.", ["n"]),
        ("For a car insurance form, it could cost you real money.", ["j:S01/C131:2"]),
    ]),
    (H4, "小字陷阱：药品标签、序列号、停车牌小字，正是大家想让它读的东西。", [
        ("Small text is the other trap.", ["n"]),
        ("Medicine labels, serial numbers, the fine print on a parking sign.", ["n"]),
        ("Those are exactly the things people want help reading, and exactly where OpenAI says the model can slip.",
         ["f:S01/C131"]),
    ]),
    (H4, "社区反例：X 用户只听到嗯嗯，然后是尴尬的沉默。说明发帖时间在这次更新前两天。", [
        ("And it's not only fine print.", ["n"]),
        ("On X, a user wrote that they reached for GPT live voice because they needed help and didn't want to type.",
         ["f:S02/C191"]),
        ("All they got back was mhm while they talked, and when they stopped, there was no answer, just awkward silence.",
         ["f:S02/C192", "f:S02/C193"]),
        ("That post went up a couple of days before this release, so it's about the older voice model.", ["f:S02/C191"]),
        ("But it shows the catch with a model that chooses its own timing.", ["n"]),
        ("Sometimes it picks the wrong moment, in either direction.", ["j:S02/C192:2"]),
    ]),
    (H4, "隐私：官方说摄像头只在你打开时工作，但画面里有什么就传什么。", [
        ("Then there's the camera itself.", ["n"]),
        ("OpenAI says you're always in control of what ChatGPT sees.", ["f:S01/C35"]),
        ("The camera is only active when you turn on live video.", ["f:S01/C35"]),
        ("That's reassuring.", ["n"]),
        ("It's also exactly how the feature works: whatever is in the frame goes to the model.", ["f:S01/C47"]),
        ("Your kitchen.", ["n"]),
        ("Your desk.", ["n"]),
        ("The mail on the counter.", ["n"]),
        ("The person walking behind you.", ["n"]),
    ]),
    (H4, "插话本身也可能是打扰。", [
        ("And the timing cuts the other way, too.", ["n"]),
        ("OpenAI says the model can distinguish between speakers, and recognize when it's being addressed, even in noisy environments.",
         ["f:S01/C53"]),
        ("But a model that can jump in at any moment?", ["n"]),
        ("It can also interrupt when you just want to think.", ["j:S01/C71:2"]),
        ("For some people, that will feel less like assistance, and more like an interruption.", ["n"]),
        ("The solution is partly in your hands.", ["n"]),
        ("Explain how much detail you want, and when to stay quiet.", ["f:S01/C51"]),
        ("OpenAI says following those instructions is a major part of this update.", ["f:S01/C51"]),
    ]),
    (H4, "谁先别用 + 锚句。", [
        ("So, who should probably skip it for now?", ["n"]),
        ("Anyone who requires a precise answer on the first attempt, anything involving tiny print, and anything you wouldn't want visible on camera.",
         ["j:S01/C131:2"]),
        ("It can watch your hands, but it can't watch its own mistakes.", ["j:S01/C131:2"]),
    ]),
    # ---------------- B5 minimum step ----------------
    (H5, "减法兜底：上手前问自己两件事。", [
        ("If you'd like a simple first step, try this.", ["n"]),
        ("Before activating the camera, ask yourself a couple of honest questions.", ["n"]),
        ("Would I comfortably let a friend watch over my shoulder for this?", ["n"]),
        ("And if it makes a mistake, would I notice immediately?", ["n"]),
    ]),
    (H5, "两个都是肯定就去试：开语音、点右上角视频图标，或加号菜单里选共享屏幕。", [
        ("If both answers are yes, go ahead.", ["n"]),
        ("Start a voice conversation in ChatGPT and tap the video icon in the top right corner.", ["f:S01/C65"]),
        ("Or open the plus menu and choose Share screen.", ["f:S01/C78"]),
        ("Start with something low stakes, like a phone setting you can never find.", ["n"]),
    ]),
    # ---------------- B6 callback ----------------
    (H6, "回扣开场书架：它能抓到装反的板子，也可能说你做完了没做的步骤。", [
        ("Back to that shelf.", ["n"]),
        ("It noticed the flipped panel, because it was watching while you were talking.", ["n"]),
        ("That's the real upgrade.", ["j:S01/C46:2"]),
        ("But it can also announce that a step is finished, when it actually isn't.", ["f:S01/C131"]),
        ("So let it watch.", ["n"]),
        ("Let it interrupt.", ["n"]),
        ("And keep checking the screws, yourself.", ["n"]),
    ]),
    (H6, "回扣开场的说法：不是长了眼睛，是有了时机。", [
        ("So, is it really ChatGPT with eyes?", ["n"]),
        ("Not exactly.", ["n"]),
        ("It's ChatGPT with timing.", ["n"]),
        ("And timing is precisely the part you'll still have to keep an eye on, personally.", ["n"]),
    ]),
    (H6, "收束锚句，留半拍。", [
        ("Live help just got real.", ["n"]),
        ("Checking its work is still your job.", ["n"]),
    ]),
]
