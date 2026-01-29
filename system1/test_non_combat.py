"""
测试非战斗故事：验证 peaceful_ending_sequence 和 early_exit 是否正常工作
"""
from encounter_lib import EncounterBuilder

def test_peaceful_story():
    """纯对话/帮助类故事（无战斗）"""
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A", "Tag_B"])
    
    builder.init_actors()
    builder.regroup_from_player()
    
    builder.npc_say("Tag_A", "Player", "旅行者，你能帮我找回丢失的包裹吗？", 3)
    builder.npc_react("Tag_A", "Shy")
    builder.wait(1.0)
    
    builder.ui_ask("help_choice", "你愿意帮助他吗？", "帮助", "拒绝")
    builder.if_choice("help_choice", "帮助")
    builder.npc_say("Tag_A", "Player", "太好了！包裹就在那边的树下。", 3)
    builder.npc_react("Tag_A", "Happy")
    builder.wait(1.0)
    builder.peaceful_ending_sequence("谢谢你，旅行者！", "你获得了50金币。")
    builder.end_if()
    
    builder.if_choice("help_choice", "拒绝")
    builder.early_exit("你离开了这里。", "Shy")
    builder.end_if()
    
    lua = builder.build()
    print(lua[:200])  # 打印前200字符验证
    print("\n...\n")
    print(f"总行数: {lua.count(chr(10)) + 1}")

if __name__ == "__main__":
    test_peaceful_story()
