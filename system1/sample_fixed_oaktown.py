from encounter_lib import EncounterBuilder


def main():
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A", "Tag_B", "Tag_C", "Tag_D", "Tag_E"])

    # 开场三连（rule 强制）
    builder.init_actors()
    builder.regroup_from_player()

    # 开场气氛与演出（Say 之间加短 Wait，避免异步气泡叠在一起）
    builder.start_loop("Tag_A", "Pray")
    builder.start_loop("Tag_B", "Scared")
    builder.start_loop("Tag_C", "Shy")
    builder.start_loop("Tag_D", "Shy")

    builder.npc_say(
        "Tag_A",
        "Player",
        "旅行者，你来得正是时候！橡木镇正被山谷里的石怪侵扰，田地被毁，孩子都不敢出门。我们恳请你出手相助。",
        4,
    )
    builder.npc_react("Tag_A", "Shy")
    builder.wait(1.2)

    builder.npc_say("Tag_B", "Player", "最近的石怪越来越凶了……我昨晚听见石头在喘气。", 3)
    builder.npc_react("Tag_B", "Scared")
    builder.wait(1.0)

    builder.npc_say("Tag_C", "Player", "我听说它们会把人变成石头……真的会吗？", 3)
    builder.npc_react("Tag_C", "Scared")
    builder.wait(1.0)

    builder.npc_say("Tag_D", "Player", "麦田快没了。要是再这样下去，冬天会饿死人。", 3)
    builder.npc_react("Tag_D", "Frustrated")
    builder.wait(1.2)

    # 第一段玩家参与（rule 强制）
    builder.ui_ask_many("initialChoice", "你怎么回应长老的求助？", ["正义的使者", "谨慎的怀疑", "冷漠拒绝"])

    builder.if_choice("initialChoice", "正义的使者")
    builder.ui_toast("你：邪恶必须被铲除，我会帮助你们。")
    builder.npc_say("Tag_A", "Player", "太好了！火光会记住你的名字。", 3)
    builder.npc_react("Tag_A", "Admiring")
    builder.wait(1.0)
    builder.end_if()

    builder.if_choice("initialChoice", "谨慎的怀疑")
    builder.ui_toast("你：我得先弄清契约和石怪的由来。")
    builder.npc_say("Tag_A", "Player", "当然。只是时间不多——石怪不会等我们讲完道理。", 3)
    builder.npc_react("Tag_A", "Shy")
    builder.wait(1.0)
    builder.npc_say("Tag_D", "Tag_A", "契约的字迹像被动过手脚……", 3)
    builder.npc_react("Tag_D", "Shy")
    builder.wait(1.0)
    builder.npc_say("Tag_A", "Tag_D", "别乱说。先活下来，再谈真伪。", 3)
    builder.npc_react("Tag_A", "Frustrated")
    builder.wait(1.0)
    builder.end_if()

    builder.if_choice("initialChoice", "冷漠拒绝")
    builder.npc_say("Tag_A", "Player", "好吧……希望你别在夜里听见自己的脚步声。", 3)
    builder.npc_react("Tag_A", "Shy")
    builder.wait(1.0)
    builder.ui_ask("stayChoice", "你转身要离开，是否留下再听听？", "留下再听听", "转身离开")
    builder.if_choice("stayChoice", "留下再听听")
    builder.ui_toast("你：我留下再听听。")
    builder.npc_say("Tag_B", "Player", "其实……我们害怕的不止是石怪。", 3)
    builder.npc_react("Tag_B", "Shy")
    builder.wait(1.0)
    builder.end_if()
    builder.if_choice("stayChoice", "转身离开")
    builder.ui_toast("你：此事与我无关，我离开。")
    builder.npc_say("Tag_C", "Player", "等等——外面太危险了！", 3)
    builder.npc_react("Tag_C", "Scared")
    builder.wait(2.0)
    builder.end_if()
    builder.end_if()

    # 第二段参与：临战选择
    builder.wait(1.2)
    builder.ui_ask("prepChoice", "此刻你准备做什么？", "准备战斗", "环顾寻找线索")
    builder.if_choice("prepChoice", "准备战斗")
    builder.npc_say("Tag_A", "Player", "好。把脚步踩稳，别让恐惧抢先。", 3)
    builder.npc_react("Tag_A", "Admiring")
    builder.wait(1.0)
    builder.end_if()
    builder.if_choice("prepChoice", "环顾寻找线索")
    builder.npc_say("Tag_D", "Player", "我陪你。石怪的来路，总会留下痕迹。", 3)
    builder.npc_react("Tag_D", "Shy")
    builder.wait(1.0)
    builder.end_if()

    # 进入战斗前：必须清理循环动画（rule 4.2）
    builder.stop_all_loops()
    builder.npc_say("Tag_E", "Player", "外来者，我闻到了破碎契约的气息。", 3)
    builder.npc_react("Tag_E", "Scared")
    builder.wait(1.0)

    # 2. 宝箱 + Toast + Wait（rule 4.4）
    builder.spawn_chest("武器宝箱1", 40, 10)
    builder.ui_toast("掉落了一个武器宝箱，拾取以备战。")
    builder.wait(2.0)

    # 3. 刷怪 -> 战斗等待 30（rule 4.4）
    builder.spawn_spawner("刷怪器_非人", 80, 20, "stoneSpawn")
    builder.spawn_spawner("刷怪器_人形", 100, -20, "guardianSpawn")
    builder.ui_toast("石怪逼近！你握紧武器，战斗开始。")
    builder.wait(30.0)

    # 4. ONLY VICTORY：战后必须 StopLoop + Happy/Admiring + 感谢（rule 4.4）
    builder.stop_all_loops()
    builder.start_loop("Tag_B", "Happy")
    builder.start_loop("Tag_C", "Admiring")
    builder.start_loop("Tag_D", "Happy")
    builder.npc_say("Tag_A", "Player", "你做到了！橡木镇欠你一个人情。", 3)
    builder.npc_react("Tag_A", "Happy")
    builder.wait(1.2)

    # 战后真相揭露 + 终局选择
    builder.npc_say("Tag_E", "Player", "外来者，你被谎言蒙蔽了双眼。看看这个……", 3)
    builder.npc_react("Tag_E", "Shy")
    builder.wait(1.2)

    builder.npc_say("Tag_E", "Player", "羊皮契约被伪造。真正的守护者血脉在这里。你要站在哪一边？", 4)
    builder.npc_react("Tag_E", "Frustrated")
    builder.wait(1.0)

    builder.ui_ask_many("truthChoice", "真相揭露后，你的抉择？", ["秩序守护者", "真相揭示者", "调停谈判家"])

    builder.if_choice("truthChoice", "秩序守护者")
    builder.ui_toast("你：契约就是契约，我既已答应，便会履行到底。")
    builder.npc_say("Tag_A", "Player", "谢谢你。等风停了，我会把奖赏亲手交给你。", 3)
    builder.npc_react("Tag_A", "Happy")
    builder.ui_toast("你获得了100金币。")
    builder.end_if()

    builder.if_choice("truthChoice", "真相揭示者")
    builder.ui_toast("你：真相必须大白于天下。")
    builder.start_loop("Tag_A", "Frustrated")
    builder.npc_say("Tag_A", "Player", "你这个叛徒！", 3)
    builder.npc_react("Tag_A", "Frustrated")
    builder.wait(1.0)
    builder.npc_say("Tag_E", "Player", "谢谢你，旅行者。", 3)
    builder.npc_react("Tag_E", "Happy")
    builder.ui_toast("你获得了称号：真相探寻者。")
    builder.end_if()

    builder.if_choice("truthChoice", "调停谈判家")
    builder.ui_toast("你：仇恨的循环必须被打破——谈判。")
    builder.ui_ask("talkResult", "说服是否成功？", "成功说服", "未能说服")
    builder.if_choice("talkResult", "成功说服")
    builder.npc_say("Tag_A", "Player", "……好。我愿意试一次。", 3)
    builder.npc_react("Tag_A", "Happy")
    builder.ui_toast("你获得了同伴：幼年自然之灵。")
    builder.end_if()
    builder.if_choice("talkResult", "未能说服")
    builder.npc_say("Tag_E", "Player", "那就等下一次月亮转黑。", 3)
    builder.npc_react("Tag_E", "Run")
    builder.wait(2.0)
    builder.end_if()
    builder.end_if()

    builder.stop_all_loops()
    builder.npc_exit_and_destroy(220)

    print(builder.build())


if __name__ == "__main__":
    main()

