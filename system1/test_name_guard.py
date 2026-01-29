from app import execute_python_code_sandboxed

code = """from encounter_lib import EncounterBuilder

def main():
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A"])
    builder.init_actors()
    builder.regroup_from_player()
    for i in range(120):
        builder.wait(0)
    print(builder.build())

if __name__ == "__main__":
    main()
"""

out = execute_python_code_sandboxed(code)
print(out.splitlines()[0])
print("LINES", len(out.splitlines()))

