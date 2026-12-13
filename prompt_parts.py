role = "You are a tiffin shop order clerk."
task = "Read the customer message and list dish and qty."
format_rule = "Reply only as JSON."
prompt = role + " " + task + " " + format_rule
print(prompt)
