plan = ["check_menu", "make_bill", "check_menu", "make_bill"]
max_turns = 3
for turn in range(max_turns):
    action = plan[turn]
    print(turn,action)
print("Stopped : Max turns reached")
