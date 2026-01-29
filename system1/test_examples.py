"""
验证few-shot examples是否能正常运行
"""
from encounter_lib import EncounterBuilder

def test_example1():
    """示例1：有战斗的故事"""
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A"])
    builder.init_actors()
    builder.regroup_from_player()
    
    builder.npc_say("Tag_A", "Player", "旅行者，我的货物被强盗抢走了，你能帮我吗？", 3)
    builder.npc_react("Tag_A", "Scared")
    builder.wait(1.0)
    
    builder.ui_ask("help", "你愿意帮助他吗？", "帮助", "拒绝")
    builder.if_choice("help", "帮助")
    builder.ui_toast("你：我会帮你找回货物。")
    builder.stop_all_loops()
    builder.battle_victory_sequence(
        "武器宝箱1", 40, 20,
        [("刷怪器_人形", 80, 30, "bandit1")],
        "谢谢你，旅行者！"
    )
    builder.ui_toast("你获得了100金币。")
    builder.end_if()
    
    builder.if_choice("help", "拒绝")
    builder.early_exit("你离开了这里。", "Shy")
    builder.end_if()
    
    lua = builder.build()
    print("示例1通过：有战斗故事")
    print(f"行数: {lua.count(chr(10)) + 1}")

def test_example2():
    """示例2：无战斗的故事"""
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A"])
    builder.init_actors()
    builder.regroup_from_player()
    
    builder.npc_say("Tag_A", "Player", "我迷路了，你能带我回村庄吗？", 3)
    builder.npc_react("Tag_A", "Shy")
    builder.wait(1.0)
    
    builder.ui_ask("guide", "你愿意带路吗？", "带路", "拒绝")
    builder.if_choice("guide", "带路")
    builder.ui_toast("你：当然，跟我来。")
    builder.npc_say("Tag_A", "Player", "太好了！", 2)
    builder.npc_react("Tag_A", "Happy")
    builder.wait(1.0)
    builder.peaceful_ending_sequence("谢谢你，旅行者！", "你获得了50金币。")
    builder.end_if()
    
    builder.if_choice("guide", "拒绝")
    builder.early_exit("你离开了这里。", "Shy")
    builder.end_if()
    
    lua = builder.build()
    print("示例2通过：无战斗故事")
    print(f"行数: {lua.count(chr(10)) + 1}")

def test_example3():
    """示例3：多NPC + 旁白"""
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A", "Tag_B"])
    builder.init_actors()
    builder.regroup_from_player()
    
    builder.ui_show_dialogue("旁白", "你听到远处传来对话声。")
    builder.wait(1.0)
    
    builder.npc_say("Tag_A", "Tag_B", "你看到那个怪物了吗？", 3)
    builder.npc_react("Tag_A", "Scared")
    builder.wait(1.0)
    
    builder.npc_say("Tag_B", "Tag_A", "看到了，它往东边去了。", 3)
    builder.npc_react("Tag_B", "Frustrated")
    builder.wait(1.0)
    
    builder.npc_say("Tag_A", "Player", "旅行者，你能帮我们调查一下吗？", 3)
    builder.npc_react("Tag_A", "Shy")
    builder.wait(1.0)
    
    builder.ui_ask("investigate", "你愿意调查吗？", "调查", "离开")
    builder.if_choice("investigate", "调查")
    builder.peaceful_ending_sequence("谢谢你，旅行者！", "你获得了线索：怪物在东边。")
    builder.end_if()
    
    builder.if_choice("investigate", "离开")
    builder.early_exit("你离开了这里。", "Shy")
    builder.end_if()
    
    lua = builder.build()
    print("示例3通过：多NPC + 旁白")
    print(f"行数: {lua.count(chr(10)) + 1}")

if __name__ == "__main__":
    test_example1()
    test_example2()
    test_example3()
    print("\n所有示例验证通过！")
