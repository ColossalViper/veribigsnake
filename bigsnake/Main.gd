extends Node2D


var file

var mode = "text"
var currentLine
var speaker = "M"

var goals = []

var flags = {}
var standardBlanc = ["blanc"]
var next_scene = [["blanc", -666]]
var standardConflict = ["CONFLICT"]
var pre_scene = []
var pre_scening = false

var prev_scenes = []
var prev_tracks = []

var storedCards = []

var selected = [-1, -1]

var endingChecker = false
var delayer = true
var endingsChecked = {"B_pleasure/5": 0, "A_dialogue/cum": 0, "conversation/blanc": 0, "goToMenu": 0}
var eventsChecked = {"chaos/amulet": 0, "chaos/B": 0, "chaos/C_a": 0, "chaos/tickle": 0, "act2/blanc": 0, "blanc": 0, "chaos/babbleA": 0, "chaos/babbleB": 0, "chaos/babbleC": 0, "chaos/hideHead": 0, "act2/read1": 0, "snake/fish": 0}
var endingTimer = 0.1
var endingCounter = [0, 0, 0]

var currentName = ""

var nextS = []

var useful_cards = []
var cond_cards = []

var stopWorking = false

var frameSpeaker = 0
var frameSpeakerData = {}

var deb

var click_timer = 0

# Called when the node enters the scene tree for the first time.
func _ready():
	#var acts = parse_action_list(FileAccess.open("res://scenes/actions/handjob.txt", FileAccess.READ))
	#print(parse_condition("flag:a + (flag:b * 5) + (flag:a * (5 + 3))"))
	if SaveMaster.debug:
		deb = load("res://debug_menu/debug.tscn").instantiate()
		add_child(deb)
	open_file(SaveMaster.nextFile)
	#open_file("introduction3") #introduction
	#open_file("ritual/sacrifice_body")

func reset():
	goals = []
	flags = {}
	standardBlanc = ["blanc"]
	next_scene = [["blanc", -666]]
	standardConflict = ["CONFLICT"]

func _input(event):
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT and event.pressed and Tools.click_unlock:
			if $Log.clickable(event.global_position) and (mode != "text" or SaveMaster.debug):
				$Log.click()
				return
			elif SaveMaster.debug:
				if deb.click(event.global_position):
					return
			if mode == "text" and click_timer <= 0:
				next_line()
			elif mode == "select1":
				var id = $Rows.whoClicked()
				if id[0] != -1:
					mode = "select2"
					selected = id
					$Rows.stuck(id)
			elif mode == "select2":
				var id = $Rows.whoClicked()
				if id[0] != -1:
					if id[0] == selected[0]:
						if id[1] != selected[1]:
							Decks.swap(selected, id)
							$Rows.activate(goals)
							
							mode = "forward"
							
							
							check_goals(Decks.top_cards())
							$Timer.start(2.0)
							$Rows.swap_anim(selected, id, 0.9, useful_cards + cond_cards)
							Decks.selectable = false
							for a in get_tree().get_nodes_in_group("tuto"):
								a.lol_swap()
							# Go to next dialogue !
						else:
							selected = -1
							mode = "select1"
							$Rows.unstuck(id)
					else:
						$Rows.wrong_shake(id)
	elif event is InputEventKey:
		#Decks.show_off()
		if endingChecker:
			print("\n-- Endings triggered --")
			endingStats(endingsChecked)
			print("-- Events seen --")
			endingStats(eventsChecked)
			print("-- Average length --")
			print(endingCounter[2] / float(endingCounter[1]))
		if event.is_action_pressed("escape"):
			get_tree().change_scene_to_file("res://title_screen.tscn")

func no_click():
	click_timer = 0.1

func _process(delta):
	if click_timer > 0:
		click_timer -= delta
	if endingChecker:
		endingTimer -= delta
		if endingTimer <= 0:
			endingTimer = 0.01
			if mode == "text":
				next_line()
				next_line()
			else:
				if delayer:
					if Decks.get_card(3, 0).type in ["open", "move"]:
						var swappy = 2
						if Decks.get_card(3, 2).type in ["open", "move"]:
							swappy = 1
						Decks.swap([3, 0], [3, swappy])
				endingCounter[0] += 1
				check_goals(Decks.top_cards())
				_on_Timer_timeout()

func _on_Timer_timeout():
	$Log.deactivate()
	Decks.play_cards()
	choose_next_scene()
	$Timer.stop()

func open_file(name, new_source := ""):
	#file = File.new()
	if new_source != "":
		SaveMaster.change_source(new_source)

	if FileAccess.file_exists(SaveMaster.file_source + "scenes/" + name + ".txt"):
		SaveMaster.set_cur_file(name)
		print("Opening file ", name)
		if endingChecker:
			if name in endingsChecked:
				endingsChecked[name] += 1
				rebootGame()
				return
			elif name in eventsChecked:
				eventsChecked[name] += 1
		
		file = FileAccess.open(SaveMaster.file_source + "scenes/" + name + ".txt", FileAccess.READ)
	else:
		error_log("Could not open scene file " + name)
		end_scene()
	currentName = name
	next_line()

func reload_file(name, line):
	if mode == "text":
		#print("Reloading ", name," at line ",line)
		file = FileAccess.open(SaveMaster.file_source + "scenes/" + name + ".txt", FileAccess.READ)
		currentName = name
		for i in range(line):
			file.get_line()
		next_line()

func endingStats(e):
	for a in e:
		if e[a] > 0:
			print(a, " : ", e[a])

func rebootGame():
	flags = {}
	standardBlanc = "blanc"
	next_scene = [["blanc", -666]]
	standardConflict = ["CONFLICT"]
	pre_scene = []
	pre_scening = false
	Decks.reboot()
	#endingChecker = false
	storedCards = []
	goals = []
	change_back_to("A")
	endingCounter[1] += 1
	endingCounter[2] += endingCounter[0]
	endingCounter[0] = 0
	open_file("consent")

func end_scene():
	if pre_scening:
		choose_next_scene()
	else:
		mode = "select1"
		$Talk.disappear()
		$Rows.activate(goals)
		Decks.selectable = true
		for a in get_tree().get_nodes_in_group("tuto"):
			a.lol_appear()

func next_line(is_else := false): # Incapable de gérer ça pour le moment, mais ça va venir.
	if stopWorking:
		return
	currentLine = Tools.remove_comments(Tools.remove_space(file.get_line()))
	SaveMaster.next_line(file)
	if currentLine == "":
		if file.eof_reached():
			end_scene()
		else:
			next_line()
	else:
		if currentLine == "{EndText":
			update_goals()
			end_scene()
		elif currentLine == "{Actions":
			var acts = parse_action_list(file)
			mode = "actions"
			var qq = do_acts(acts, lastCards)
			if qq:
				return
			if mode == "actions":
				mode = "text"
				next_line()
		elif currentLine[0] == "+":
			var acts = [parse_action(file, currentLine)]
			mode = "actions"
			if do_acts(acts, lastCards):
				return
			if mode == "actions":
				mode = "text"
				next_line()
		elif currentLine[0] == "{":
			var lol = currentLine.split(" ")
			if lol[0] in ["{rand", "{Rand"]:
				if lol.size() > 1:
					var a = randi() % int(lol[1])
					print("Random ", a)
					for i in range(a):
						skip_to("{Rand", file)
				else:
					skip_to("{EndRand", file)
			elif lol[0] == "{If":
				#print("I'm here in If lol")
				var cond = parse_condition(currentLine.substr(4))
				if not check_cond(cond, lastCards):
					skip_to("}", file)
					next_line(true)
					return
			elif lol[0] == "{Else":
				#print("I'm here in Else lol")
				if not is_else:
					skip_to("}", file)
			elif lol[0] == "{Goal":
				var bb = goal_pass(currentLine, file)
				goals.append(bb)
			next_line()
		elif currentLine == "}":
			next_line()
		else:
			mode = "text"
			currentLine = check_speaker(currentLine)
			$Rows.deactivate()
			$Talk.saySomething(check_string(currentLine, lastCards), speaker, frameSpeaker)
			#$Rows.set_visible(false)

func skip_to(a, f):
	#print("Skipping to ",a)
	var l = "6666666"
	var count = 1
	while count > 0:
		if f.eof_reached():
			error_log('Reached the end of the file before finding the end of a block. Did you forget a ' + a + ' ?')
			return
		l = Tools.remove_space(f.get_line())
		SaveMaster.next_line(f)
		if l == "":
			continue
		if l[0] == "{":
			l[1] = l[1].capitalize()
		#print(l, count)
		if l == a:
			count -= 1
		if a in ["{Else"] and l.split(" ")[0] == "{If":
			count += 1
		elif a == "}" and l[0] == "{":
			if l.substr(0, 5) != "{Rand" and l != "{EndRand" and l[-1] != "}":
				count += 1

func check_speaker(line):
	var new_line = ""
	var found = false
	var num_space = 0
	for i in range(line.length()):
		new_line = new_line + line[i]
		if found:
			continue
		elif line[i] == ":":
			found = true
			extract_speaker(new_line)
			new_line = ""
		elif line[i] == " ":
			if num_space == 0:
				num_space += 1
			else:
				found = true

	if new_line[0] == " ":
		new_line = new_line.substr(1)

	return new_line
	
func extract_speaker(word):
	word = word.to_lower().replace(":", "").replace(" ", "")
	var possible_abreviations = {}
	if word in possible_abreviations:
		word = possible_abreviations[word]
		
	speaker = word
	if speaker in frameSpeakerData:
		frameSpeaker = frameSpeakerData[speaker]
	else:
		frameSpeaker = 0

func getFromLine(txt, i):
	var result = ""
	for j in range(i, txt.length()):
		result += txt[j]
	return result

func update_goals():
	#Decks.show_off()
	var newL = file.get_line()
	SaveMaster.next_line(file)
	
	#var currentGoal = {} # give it a name and a success failure later
	
	while newL != "":
		newL = Tools.remove_space(newL)
		if newL.substr(0, 5) == "{Goal":
			var bb = goal_pass(newL, file)
			goals.append(bb)
			#print("New goal \n",bb)
		elif newL == "{Actions":
			var acts = parse_action_list(file)
			goals.append({"text": "", "success": acts, "fail": [], "conditions": ["true"]})
		newL = file.get_line()
		SaveMaster.next_line(file)

	#print("")
	#print("New Goals just dropped :")
	#print(goals)

func goal_pass(newL, f):
	var lol = newL.split(" ")
	if lol.size() >= 2:
		lol = lol[1]
	else:
		lol = ""
	var currentGoal = parse_goal(f, lol)
	return currentGoal

func remove_goals(id):
	#print("trying to remove ",id)
	for i in range(goals.size() - 1, -1, -1):
		if goals[i]["id"] == id:
			goals.remove_at(i)
		
func parse_goal(f, id := ""):
	var tt = Tools.remove_space(f.get_line())
	SaveMaster.next_line(f)
	if tt == "none":
		tt = ""
	var g = {"text": tt, "success": [], "fail": [], "id": id}
	var newL = Tools.remove_space(f.get_line())
	SaveMaster.next_line(f)
	
	while newL != "}" and not f.eof_reached():
		if newL.substr(0, 10) == "{Condition":
			g["conditions"] = parse_condition(newL.substr(11))
		elif newL.substr(0, 8) == "{Success":
			g["success"] = g["success"] + parse_action_list(f)
		
		newL = Tools.remove_space(f.get_line())
		SaveMaster.next_line(f)
	return g
	
func parse_action_list(f):
	var success = []
	var newL = parse_action(f)
	
	while newL:
		#print("My newL ",newL)
		if newL["type"] == "else":
			success[-1]["target"] = newL["consequences"]
		elif newL["type"] == "not action":
			pass
		else:
			success.append(newL)
		
		newL = parse_action(f)
	
	return success

func capital(s):
	return s.substr(0, 1).to_upper() + s.substr(1)

func parse_action(f, newL := "#"):
	var action = {"type": null, "target": null, "value": null, "condition": null, "consequences": []} # type of action and then specific contents
	
	#var newL = "#"
	while newL[0] == "#":
		newL = Tools.remove_space(f.get_line())
		SaveMaster.next_line(f)
		if f.eof_reached():
			return null
		
	if newL == "" or newL[0] == "}":
		return null
		
	if newL[0] == "+":
		var arr = Array(newL.substr(2).split(" "))
		#print(arr)
		while arr.size() <= 2:
			arr.append("")
		action["type"] = capital(arr[0])
		action["target"] = arr[1]
		action["value"] = arr[2]
		if arr.size() > 3:
			arr.pop_front()
			arr.pop_front()
			arr.pop_front()
			action["consequences"] = Array(arr)
		if action["type"] in ["AddFlag", "SetFlag"]:
			var res = action["value"]
			for vv in action["consequences"]:
				res = res + " " + vv
			action["value"] = parse_condition(res)
			action["consequences"] = []
	
	elif newL.substr(0, 3) == "{If":
		#print("IF -------------------------------------")
		action["type"] = "if"
		action["condition"] = parse_condition(newL.substr(4))
		action["consequences"] = parse_action_list(f)
		#print("End of the IF --------------------------")
		
	elif newL == "{Else":
		#print("ELSE -----------------------------------")
		action["type"] = "else"
		action["consequences"] = parse_action_list(f)
		#print("End of the ELSE --------------------------")
	
	elif newL.substr(0, 5) == "{Goal":
		var bb = goal_pass(newL, f)
		action["type"] = "goal"
		action["value"] = bb
		
	else:
		action["type"] = "not action"
	
	return action

func parse_value(l):
	if l.size() == 1:
		return l[0]

func parse_condition(textLine): # Might need to go back to that later for not statements etc...
	#print("My textLine is ", textLine)
	textLine = textLine.replace("}", "").replace("(", " ( ").replace(")", " ) ")
	for oper in ["+", "-", "*", "/", "==", "!=", "%"]:
		textLine = textLine.replace(oper, " " + oper + " ")
	textLine = Array(textLine.replace("}", "").split(" "))
	textLine = textLine.filter(func(e): return e != "")
	var a = parse_cond_rec(textLine)
	#print("Condition found : ",a)
	return a

func is_not(a):
	if a is Array:
		return false
	else:
		return a == "not"

func parse_cond_rec(condArr):
	#print("Parsing : ",condArr)
	var start = -1
	var count = 1
	for i in range(condArr.size()):
		if condArr[i] is Array:
			continue
		if condArr[i] == "(":
			if start == -1:
				start = i
			else:
				count += 1
		elif condArr[i] == ")":
			if start != -1:
				count -= 1
				if count <= 0:
					var middle = parse_cond_rec(condArr.slice(start + 1, i))
					return parse_cond_rec(condArr.slice(0, start) + [middle] + condArr.slice(i + 1))
	
	if condArr.size() <= 1:
		if condArr[0] is Array:
			condArr = condArr[0]
		return condArr
	elif is_not(condArr[0]):
		return ["not", [parse_cond_rec(condArr.slice(1))]]
	else:
		# Let's find where is the first ground level operator (will do that later when parenthesises are added)
		for oper in ["and", "or", "<=", "<", ">=", ">", "+", "-", "*", "/", "==", "!=", "rand", "%"]:
			if oper in condArr:
				var idx = condArr.find(oper)
				return [oper, [parse_cond_rec(condArr.slice(0, idx)), parse_cond_rec(condArr.slice(idx + 1))]]

var lastCards = []
func check_goals(cards):
	lastCards = cards
	Decks.notDrawn = true
	var cards_type = []
	cond_cards = []
	useful_cards = []
	
	var j = 0
	for c in cards:
		if c.say != "None":
			var overwrite = add_follow_up(c.say, c.priority, c.track)
			if overwrite == 2:
				useful_cards = [j]
			elif overwrite == 1:
				useful_cards.append(j)
			elif overwrite == 3:
				cond_cards.append(j)
		cards_type.append(c.type)
		j += 1
	#print(cards_type)
	for i in range(goals.size() - 1, -1, -1):
		var g = goals[i]
		#print(" ")
		#print(g)
		if check_cond(g["conditions"], cards):
			do_acts(g["success"], cards)
			#for a in g["success"]:
			#	do_action(a,cards)
			goals.remove_at(i)
	Decks.notDrawn = false

func is_there_talk(cards):
	var res = false
	for c in cards:
		if c.say != "None":
			res = true
		if c.type == "silence" and false: # I have doubts about that part lol
			return false
	return res

func check_string(s, cards := []):
	s = s.replace('""', "")
	var ls = s.split("\\")
	var res = ""
	for i in range(ls.size()):
		if i % 2 == 0:
			res += ls[i]
		else:
			var cc = check_cond(parse_condition(ls[i]), cards)
			print(ls[i], ": ", cc)
			res += str(cc)
	return res

func check_cond(cond, cards):
	#print("Checking ",cond)
	if cond.size() == 1:
		if ":" in cond[0]:
			var fla = cond[0].split(":")
			if fla[0] == "flag":
				if fla[1] in flags:
					return int(flags[fla[1]])
				else:
					return 0
			elif fla[0] in "0123":
				var n = int(fla[0])
				if cards.size() > n:
					var res = cards[n].type == fla[1]
					if res:
						cond_cards.append(n)
					return res
				else:
					return false
			elif fla[0] == "deck":
				var i = int(fla[1])
				if i >= 0 and i < cards.size():
					return cards[i].type
				else:
					return ""
					# return Decks.top_card_from(fla[1]).type
		elif cond[0] == "true":
			return true
		elif "&" in cond[0]:
			if cond[0] == "&noise":
				return is_there_talk(cards)
		elif "0" in cond[0] or cond[0].to_int() != 0:
			return cond[0].to_int()
		else:
			var j = 0
			var cL = []
			for c in cards:
				if cond[0] == c.type:
					cL.append(j)
				j += 1
			cond_cards = cond_cards + cL
			return cL.size() > 0
	elif cond[0] == "<=":
		return check_cond(cond[1][0], cards) <= check_cond(cond[1][1], cards)
	elif cond[0] == ">=":
		return check_cond(cond[1][0], cards) >= check_cond(cond[1][1], cards)
	elif cond[0] == "<":
		return check_cond(cond[1][0], cards) < check_cond(cond[1][1], cards)
	elif cond[0] == ">":
		return check_cond(cond[1][0], cards) > check_cond(cond[1][1], cards)
	elif cond[0] == "+":
		return check_cond(cond[1][0], cards) + check_cond(cond[1][1], cards)
	elif cond[0] == "-":
		return check_cond(cond[1][0], cards) - check_cond(cond[1][1], cards)
	elif cond[0] == "*":
		return check_cond(cond[1][0], cards) * check_cond(cond[1][1], cards)
	elif cond[0] == "/":
		return check_cond(cond[1][0], cards) / check_cond(cond[1][1], cards)
	elif cond[0] == "and":
		#print("checking a and condition let's go")
		#print("  ",cond[1][0]," ",check_cond(cond[1][0],cards))
		#print("  ",cond[1][1]," ",check_cond(cond[1][1],cards))
		return check_cond(cond[1][0], cards) and check_cond(cond[1][1], cards)
	elif cond[0] == "or":
		return check_cond(cond[1][0], cards) or check_cond(cond[1][1], cards)
	elif cond[0] == "not":
		return not check_cond(cond[1][0], cards)
	elif cond[0] == "==":
		return check_cond(cond[1][0], cards) == check_cond(cond[1][1], cards)
	elif cond[0] == "!=":
		return check_cond(cond[1][0], cards) != check_cond(cond[1][1], cards)
	elif cond[0] == "rand":
		var ff = check_cond(cond[1][0], cards)
		return randi() % (check_cond(cond[1][1], cards) - ff) + ff
	elif cond[0] == "%":
		return check_cond(cond[1][0], cards) % check_cond(cond[1][1], cards)

func error_log(t):
	$Log.add_txt(t, "DEBUG_ERROR")

func do_acts(acts, cards := []):
	for a in acts:
		var qq = do_action(a, cards)
		if qq:
			return true
	return false

func do_action(a, cards := []):
	#print("Acting ",a)
	if a["type"] == "AddFlag":
		add_flag(a["target"], check_cond(a["value"], cards))
	elif a["type"] == "SetFlag":
		set_flag(a["target"], check_cond(a["value"], cards))
	elif a["type"] == "if":
		if check_cond(a["condition"], cards):
			return do_acts(a["consequences"], cards)
		elif a["target"] != null:
			return do_acts(a["target"], cards)
	elif a["type"] == "NewScene":
		var track = 0
		if a["consequences"].size() >= 1:
			track = int(a["consequences"][0])
		var overwrite = add_follow_up(check_string(a["target"], cards), int(a["value"]), track)
		if overwrite == 2:
			useful_cards = []
	elif a["type"] == "SetFrameSpeaker":
		#print("My boy ", a["target"], " is now ", str(a["value"]))
		frameSpeakerData[a["target"].to_lower()] = int(a["value"])
	elif a["type"] == "NewPreScene":
		print("Adding pre scene ", check_string(a["target"], cards))
		add_follow_up(check_string(a["target"], cards), int(a["value"]), -1)
	elif a["type"] == "CardRemove":
		Decks.remove_cards(a)
	elif a["type"] in ["CardAdd", "AddCard"]:
		if a["value"] == "":
			error_log("Missing card_name argument for card add")
		else:
			Decks.add_cards(a)
	elif a["type"] in ["CardAddQuick", "AddCardQuick"]:
		Decks.add_cards_quick(a)
	elif a["type"] in ["CardAddUrgent", "AddCardUrgent"]:
		Decks.add_cards_urgent(a)
	elif a["type"] == "ChangeBack":
		change_back_to(a["target"])
		#$Decor.animation = a["target"]
	elif a["type"] == "GoalRemove":
		remove_goals(a["target"])
	elif a["type"] == "LoadDeck":
		Decks.change_deck(int(a["target"]), a["value"])
	elif a["type"] == "CreateDeck":
		Decks.create_deck(a["target"], a["value"])
	elif a["type"] == "ChangeBlanc":
		var jj = 0
		if a["value"]:
			jj = int(a["value"])
		if jj >= 0:
			if jj >= next_scene.size():
				pad_scene_list(jj)
		standardBlanc[jj] = check_string(a["target"], cards)
		if next_scene[jj][1] <= -666:
			next_scene[jj] = [standardBlanc[jj], -666]
	elif a["type"] == "ChangeConflict":
		var jj = 0
		if a["value"]:
			jj = int(a["value"])
		if jj >= 0:
			if jj >= next_scene.size():
				pad_scene_list(jj)
		standardConflict[jj] = check_string(a["target"], cards)
	elif a["type"] in ["DeckShuffle", "ShuffleDeck"]:
		Decks.shuffleLol(a["target"])
	elif a["type"] == "Store":
		storedCards = storedCards + Decks.give_away(a["target"], a["value"])
	elif a["type"] == "Unstore":
		for card in storedCards:
			Decks.add_existing_card(card, a["target"])
		Decks.shuffleLol(a["target"])
	elif a["type"] == "GoToMenu":
		if endingChecker:
			endingsChecked["goToMenu"] += 1
			rebootGame()
			return true
		stopWorking = true
		SaveMaster.save_progress()
		get_tree().change_scene_to_file("res://title_screen.tscn")
	elif a["type"] == "AddBooster":
		SaveMaster.add_booster()
	elif a["type"] == "AddEditable":
		SaveMaster.add_editable(a["target"])
	elif a["type"] == "DeckBack":
		get_node("Rows/Row" + str(a["target"]) + "/Node2D").go_guy(a["value"])
	elif a["type"] == "goal":
		goals.append(a["value"])
	elif a["type"] == "ActFunc":
		#print("\nActing on " + a["target"])
		if FileAccess.file_exists(SaveMaster.file_source + "scenes/" + a["target"] + ".txt"):
			var acts = parse_action_list(FileAccess.open(SaveMaster.file_source + "scenes/" + a["target"] + ".txt", FileAccess.READ))
			#print(acts, "\n")
			return do_acts(acts, cards)
		else:
			error_log("Could not use + ActFunc because scene file " + a["target"] + "does not exist")
	elif a["type"] == "NewFile":
		open_file(a["target"])
		return true
	else:
		error_log("Unknown command: " + a["type"])
		#print("!!!!!! Lol cette commande n'existe pas : ",a["type"]," at ",currentName)
	
	return false

func add_follow_up(name, value := 0, track := 0):
	if track == -1: # Pre scene
		add_pre_scene(name, value)
		return 3
	if track >= next_scene.size():
		pad_scene_list(track)
	if next_scene[track].size() == 0:
		next_scene[track] = [name, value]
		return 2
	else:
		if value > next_scene[track][1]:
			next_scene[track] = [name, value]
			return 2
		elif value == next_scene[track][1]:
			next_scene[track] = [standardConflict[track], value]
			return 1
	return 0

func add_flag(targ, val):
	if targ in flags:
		flags[targ] += int(val)
	else:
		flags.merge({targ: int(val)})
	#print(flags)

func set_flag(targ, val):
	flags[targ] = int(val)
	#print(flags)

var scene_i = 0
func choose_next_scene():
	if not pre_scening:
		print("Choosing next scene")
		prev_scenes = pre_scene.duplicate(true)
		prev_tracks = next_scene.duplicate(true)
	pre_scening = true
	if pre_scene.size() > 0:
		open_file(pre_scene.pop_front()[0])
		return
	var n = next_scene[scene_i][0]
	#print("Standard blanc time lol ",standardBlanc)
	next_scene[scene_i] = [standardBlanc[scene_i], -666]
	scene_i += 1
	if scene_i >= next_scene.size():
		scene_i = 0
		pre_scening = false
	if n == "":
		end_scene()
	else:
		open_file(n)

func add_pre_scene(a, p := -555):
	var i = 0
	while i < pre_scene.size():
		if pre_scene[i][1] < p:
			break
		i += 1
	pre_scene.insert(i, [a, p])
	print("Pre scenes now: ", pre_scene)
	#print(pre_scene)

func pad_scene_list(n):
	while next_scene.size() <= n:
		next_scene.append(["", -666])
		standardBlanc.append("")
		standardConflict.append(standardConflict[0])

func change_back_to(a):
	for ff in get_tree().get_nodes_in_group("decor"):
		ff.queue_free()
	var fufu = SaveMaster.file_source + "decors/" + a
	var dd
	if FileAccess.file_exists(fufu + ".tscn"):
		print("LOADING " + fufu + ".tscn")
		dd = load(fufu + ".tscn").instantiate()
	else:
		dd = load("res://decors/default.tscn").instantiate()
		dd.init(a)
	$D.add_child(dd)
