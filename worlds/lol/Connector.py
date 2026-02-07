try:
    import PySimpleGUI as sg
    if not hasattr(sg, "Text"):
        raise ImportError("PySimpleGUI missing widgets")
except Exception:
    import FreeSimpleGUI as sg
import json
import requests
import os
import ast

###GET CHAMPION DATA###
versions_url = "https://ddragon.leagueoflegends.com/api/versions.json"
most_recent_version = requests.get(versions_url).json()[0]
champions_url = "https://ddragon.leagueoflegends.com/cdn/" + str(most_recent_version) + "/data/en_US/champion.json"
champions = {}
champion_data = requests.get(champions_url).json()["data"]

for champion in list(champion_data.keys()):
    champions[int(champion_data[champion]["key"])] = champion_data[champion]

###SET GLOBAL VARIABLES###
url = "https://127.0.0.1:2999/liveclientdata/allgamedata"
VICTORY_BASE_ID = 566_900000
VICTORY_STATE_FILE = "obtain_victory_state.json"
CHAMPION_VICTORY_OBJECTIVE_ID = 10
unlocked_champion_ids = []
total_lp_gained = 0
in_match = False
game_values = {
    "required_assists": 0,
    "required_cs"     : 0,
    "required_kills"  : 0,
    "required_lp"     : 0,
    "required_vs"     : 0,
    "current_lp"      : 0,
    "check_mode"      : "victories",
    "victory_checks"  : 20,
    "champion_pool_ids": []
}

###SET UP GAME COMMUNICATION PATH###
if "localappdata" in os.environ:
    game_communication_path = os.path.expandvars(r"%localappdata%/LOLAP")
else:
    game_communication_path = os.path.expandvars(r"$HOME/LOLAP")
if not os.path.exists(game_communication_path):
    os.makedirs(game_communication_path)


###DEFINE FUNCTIONS###
def get_game_data():
    try:
        return requests.get(url, verify=False).json()
    except:
        return None

def get_items(game_values):
    game_values["current_lp"] = 0
    unlocked_champion_ids.clear()
    for root, dirs, files in os.walk(game_communication_path):
        for file in files:
            if file.startswith("AP"):
                with open(os.path.join(game_communication_path, file), 'r') as f:
                    item_id = int(f.readline())
                    if item_id % 565000000 == 0:
                        game_values["current_lp"] = game_values["current_lp"] + 1
                    else:
                        unlocked_champion_ids.append(item_id % 565000000)
                    f.close()

def read_cfg(game_values):
    for root, dirs, files in os.walk(game_communication_path):
        if "Required_Assists.cfg" in files:
            with open(os.path.join(game_communication_path, "Required_Assists.cfg"), 'r') as f:
                game_values["required_assists"] = int(f.readline())
        else:
            game_values["required_assists"] = 0
        if "Required_CS.cfg" in files:
            with open(os.path.join(game_communication_path, "Required_CS.cfg"), 'r') as f:
                game_values["required_cs"] = int(f.readline())
        else:
            game_values["required_cs"] = 0
        if "Required_Kills.cfg" in files:
            with open(os.path.join(game_communication_path, "Required_Kills.cfg"), 'r') as f:
                game_values["required_kills"] = int(f.readline())
        else:
            game_values["required_kills"] = 0
        if "Required_LP.cfg" in files:
            with open(os.path.join(game_communication_path, "Required_LP.cfg"), 'r') as f:
                game_values["required_lp"] = int(f.readline())
        else:
            game_values["required_lp"] = 0
        if "Required_VS.cfg" in files:
            with open(os.path.join(game_communication_path, "Required_VS.cfg"), 'r') as f:
                game_values["required_vs"] = int(f.readline())
        else:
            game_values["required_vs"] = 0
        if "Check_Mode.cfg" in files:
            with open(os.path.join(game_communication_path, "Check_Mode.cfg"), 'r') as f:
                mode_value = str(f.readline()).strip().lower()
            if mode_value not in ["objectives", "victories", "champion_victories"]:
                mode_value = "victories"
            game_values["check_mode"] = mode_value
        else:
            game_values["check_mode"] = "victories"
        if "Victory_Checks.cfg" in files:
            with open(os.path.join(game_communication_path, "Victory_Checks.cfg"), 'r') as f:
                game_values["victory_checks"] = int(f.readline())
        else:
            game_values["victory_checks"] = 20
        if "Champion_Pool_Ids.cfg" in files:
            with open(os.path.join(game_communication_path, "Champion_Pool_Ids.cfg"), 'r') as f:
                raw_value = f.readline().strip()
            if raw_value:
                try:
                    game_values["champion_pool_ids"] = json.loads(raw_value)
                except:
                    try:
                        game_values["champion_pool_ids"] = ast.literal_eval(raw_value)
                    except:
                        game_values["champion_pool_ids"] = []
        else:
            game_values["champion_pool_ids"] = []

def load_victory_state():
    state = {"wins_sent": 0, "last_game_end_time": None, "champion_wins_sent": []}
    state_path = os.path.join(game_communication_path, VICTORY_STATE_FILE)
    if os.path.exists(state_path):
        try:
            with open(state_path, 'r') as f:
                data = json.load(f)
            if isinstance(data, dict):
                state["wins_sent"] = int(data.get("wins_sent", 0))
                state["last_game_end_time"] = data.get("last_game_end_time", None)
                champion_wins_sent = data.get("champion_wins_sent", [])
                if isinstance(champion_wins_sent, list):
                    state["champion_wins_sent"] = champion_wins_sent
        except:
            pass
    return state

def save_victory_state(state):
    state_path = os.path.join(game_communication_path, VICTORY_STATE_FILE)
    try:
        with open(state_path, 'w') as f:
            json.dump(state, f)
    except:
        pass

def get_latest_game_end_event(game_data):
    events = game_data.get("events", {}).get("Events", [])
    for event in reversed(events):
        if event.get("EventName") == "GameEnd":
            return event
    return None

def normalize_event_time(event_time):
    try:
        return float(event_time)
    except:
        return None

def handle_victory_check(game_data, game_values, victory_state):
    if game_data is None:
        return
    event = get_latest_game_end_event(game_data)
    if not event:
        return
    event_time = normalize_event_time(event.get("EventTime"))
    if event_time is None:
        event_time = 0.0
    last_time = victory_state.get("last_game_end_time")
    if last_time is not None:
        try:
            last_time_value = float(last_time)
        except:
            last_time_value = last_time
        if event_time <= last_time_value:
            return
    victory_state["last_game_end_time"] = event_time
    result = str(event.get("Result", "")).lower()
    if result == "win":
        wins_sent = int(victory_state.get("wins_sent", 0))
        victory_checks = int(game_values.get("victory_checks", 0))
        if wins_sent < victory_checks:
            next_index = wins_sent + 1
            with open(os.path.join(game_communication_path, "send" + str(VICTORY_BASE_ID + next_index)), 'w') as f:
                f.close()
            victory_state["wins_sent"] = next_index
    save_victory_state(victory_state)

def handle_champion_victory_check(game_data, victory_state):
    if game_data is None:
        return
    event = get_latest_game_end_event(game_data)
    if not event:
        return
    event_time = normalize_event_time(event.get("EventTime"))
    if event_time is None:
        event_time = 0.0
    last_time = victory_state.get("last_game_end_time")
    if last_time is not None:
        try:
            last_time_value = float(last_time)
        except:
            last_time_value = last_time
        if event_time <= last_time_value:
            return
    victory_state["last_game_end_time"] = event_time
    result = str(event.get("Result", "")).lower()
    if result == "win":
        player_name = get_player_name(game_data)
        champion_name = get_champion_name(game_data, player_name)
        champion_id = get_champion_id(champion_name)
        if champion_id in unlocked_champion_ids:
            sent_list = victory_state.get("champion_wins_sent", [])
            sent_set = set(sent_list) if isinstance(sent_list, list) else set()
            if champion_id not in sent_set:
                with open(os.path.join(game_communication_path, "send" + str(566000000 + (champion_id * 100) + CHAMPION_VICTORY_OBJECTIVE_ID)), 'w') as f:
                    f.close()
                sent_set.add(champion_id)
                victory_state["champion_wins_sent"] = sorted(list(sent_set))
    save_victory_state(victory_state)

def display_champion_list(window):
    champion_table_rows = []
    for champion_id in unlocked_champion_ids:
        champion_table_rows.append([champions[champion_id]["name"], champion_id])
    window["Champions Unlocked Table"].update(values=champion_table_rows)

def display_champion_wins(window, victory_state, game_values):
    pool_ids = game_values.get("champion_pool_ids", [])
    if not isinstance(pool_ids, list):
        pool_ids = []
    pool_ids = [int(x) for x in pool_ids if isinstance(x, int) or str(x).isdigit()]
    wins_sent = victory_state.get("champion_wins_sent", [])
    if not isinstance(wins_sent, list):
        wins_sent = []
    wins_set = set(int(x) for x in wins_sent if isinstance(x, int) or str(x).isdigit())
    pool_set = set(pool_ids)
    wins_set = wins_set & pool_set
    table_rows = []
    for champion_id in sorted(pool_ids):
        if champion_id in champions:
            status = "Won" if champion_id in wins_set else "Missing"
            table_rows.append([champions[champion_id]["name"], status])
    window["Champion Wins Table"].update(values=table_rows)
    missing_rows = []
    for champion_id in sorted(pool_set - wins_set):
        if champion_id in champions:
            missing_rows.append([champions[champion_id]["name"]])
    window["Champion Missing Table"].update(values=missing_rows)
    if pool_ids:
        remaining = len(pool_set - wins_set)
        window["Remaining Wins Text"].update(f"Remaining: {remaining}")
    else:
        window["Remaining Wins Text"].update("Remaining: ?")
    return len(wins_set), len(pool_set)

def check_champion_victory_for_goal(victory_state, game_values):
    pool_ids = game_values.get("champion_pool_ids", [])
    if not isinstance(pool_ids, list) or not pool_ids:
        return
    pool_set = set(int(x) for x in pool_ids if isinstance(x, int) or str(x).isdigit())
    wins_sent = victory_state.get("champion_wins_sent", [])
    if not isinstance(wins_sent, list):
        wins_sent = []
    wins_set = set(int(x) for x in wins_sent if isinstance(x, int) or str(x).isdigit())
    wins_set = wins_set & pool_set
    if pool_set and wins_set == pool_set:
        with open(os.path.join(game_communication_path, "victory"), 'w') as f:
            f.close()

def display_values(window, game_values, wins_count = None, total_count = None):
    value_table_rows = []
    value_table_rows.append(['Required Kills:'       , str(game_values["required_kills"])])
    value_table_rows.append(['Required Assists:'     , str(game_values["required_assists"])])
    value_table_rows.append(['Required CS:'          , str(game_values["required_cs"])])
    value_table_rows.append(['Required VS:'          , str(game_values["required_vs"])])
    value_table_rows.append(['Required LP:'          , str(game_values["required_lp"])])
    value_table_rows.append(['Current LP:'           , str(game_values["current_lp"])])
    value_table_rows.append(['Check Mode:'           , str(game_values["check_mode"])])
    value_table_rows.append(['Victory Checks:'       , str(game_values["victory_checks"])])
    if game_values["check_mode"] == "champion_victories":
        if wins_count is None or total_count is None:
            value_table_rows.append(['Champion Wins:'   , "?"])
        else:
            value_table_rows.append(['Champion Wins:'   , f"{wins_count} / {total_count}"])
    window["Values Table"].update(values=value_table_rows)

def send_starting_champion_check():
    for i in range(6):
        with open(os.path.join(game_communication_path, "send56600000" + str(i)), 'w') as f:
            f.close()

def check_lp_for_victory(game_values):
    if game_values["current_lp"] >= game_values["required_lp"] and game_values["required_lp"] != 0:
        with open(os.path.join(game_communication_path, "victory"), 'w') as f:
            f.close()

def get_player_name(game_data):
    return game_data["activePlayer"]["riotIdGameName"]

def get_champion_name(game_data, player_name):
    for player in game_data["allPlayers"]:
        if player["riotIdGameName"] == player_name:
            return player["championName"]

def get_champion_id(champion_name):
    for champion_id in champions:
        if champions[champion_id]["name"] == champion_name:
            return champion_id

def took_tower(game_data, player_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == "TurretKilled" and event["KillerName"] == player_name:
            return True
    return False

def assisted_tower(game_data, player_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == "TurretKilled" and (event["KillerName"] == player_name or player_name in event["Assisters"]):
            return True
    return False

def took_inhibitor(game_data, player_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == "InhibKilled" and event["KillerName"] == player_name:
            return True
    return False

def assisted_inhibitor(game_data, player_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == "InhibKilled" and (event["KillerName"] == player_name or player_name in event["Assisters"]):
            return True
    return False

def took_epic_monster(game_data, player_name, monster_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == monster_name + "Kill" and event["KillerName"] == player_name:
            return True
    return False

def assisted_epic_monster(game_data, player_name, monster_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == monster_name + "Kill" and (event["KillerName"] == player_name or player_name in event["Assisters"]):
            return True
    return False

def stole_epic_monster(game_data, player_name, monster_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == monster_name + "Kill" and (event["KillerName"] == player_name or player_name in event["Assisters"]) and str(event["Stolen"]) == "True":
            return True
    return False

def assisted_kill(game_data, player_name):
    for event in game_data["events"]["Events"]:
        if event["EventName"] == "ChampionKill" and (event["KillerName"] == player_name or player_name in event["Assisters"]):
            return True
    return False

def player_vision_score(game_data, player_name):
    for player in game_data["allPlayers"]:
        if player["riotIdGameName"] == player_name:
            return player["scores"]["wardScore"]
    return 0

def player_creep_score(game_data, player_name):
    for player in game_data["allPlayers"]:
        if player["riotIdGameName"] == player_name:
            return player["scores"]["creepScore"]
    return 0

def player_kills(game_data, player_name):
    for player in game_data["allPlayers"]:
        if player["riotIdGameName"] == player_name:
            return player["scores"]["kills"]
    return 0

def player_assists(game_data, player_name):
    for player in game_data["allPlayers"]:
        if player["riotIdGameName"] == player_name:
            return player["scores"]["assists"]
    return 0

def vision_score_above(game_data, player_name, score_target):
    return player_vision_score(game_data, player_name) >= score_target and score_target > 0

def creep_score_above(game_data, player_name, score_target):
    return player_creep_score(game_data, player_name) >= score_target and score_target > 0

def kills_above(game_data, player_name, score_target):
    return player_kills(game_data, player_name) >= score_target and score_target > 0

def assists_above(game_data, player_name, score_target):
    return player_assists(game_data, player_name) >= score_target and score_target > 0

def get_objectives_complete(game_data, game_values):
    objectives_complete = []
    player_name = get_player_name(game_data)
    champion_name = get_champion_name(game_data, player_name)
    champion_id = get_champion_id(champion_name)
    if champion_id in unlocked_champion_ids:
        if assisted_epic_monster(game_data, player_name, "Dragon"):
            objectives_complete.append(1)
        if assisted_epic_monster(game_data, player_name, "Herald") or assisted_epic_monster(game_data, player_name, "Horde"):
            objectives_complete.append(2)
        if assisted_epic_monster(game_data, player_name, "Baron"):
            objectives_complete.append(3)
        if assisted_tower(game_data, player_name):
            objectives_complete.append(4)
        if assisted_inhibitor(game_data, player_name):
            objectives_complete.append(5)
        if assists_above(game_data, player_name, game_values["required_assists"]):
            objectives_complete.append(6)
        if vision_score_above(game_data, player_name, game_values["required_vs"]):
            objectives_complete.append(7)
        if kills_above(game_data, player_name, game_values["required_kills"]):
            objectives_complete.append(8)
        if creep_score_above(game_data, player_name, game_values["required_cs"]):
            objectives_complete.append(9)
    send_locations(objectives_complete, champion_id)

def send_locations(objectives_complete, champion_id):
    for objective_id in objectives_complete:
        with open(os.path.join(game_communication_path, "send" + str(566000000 + (champion_id * 100) + objective_id)), 'w') as f:
            f.close()

if hasattr(sg, "theme"):
    sg.theme('DarkAmber')
elif hasattr(sg, "change_look_and_feel"):
    sg.change_look_and_feel('DarkAmber')
layout = [  [
                sg.Text('In Match: No', justification = 'center', key = "In Match Text"),
                sg.Button('Check for Match', key = "Check for Match Button", disabled_button_color = "blue")
            ],
            [   
                sg.Column(
                [   [sg.Text("Champions Unlocked")],
                    [sg.Table(
                        [
                        ], headings = ["Champion Name", "Champion ID"], key = "Champions Unlocked Table")]
                ]),
                sg.Column(
                [
                    [sg.Text("Required Values")],
                    [sg.Table(
                        [
                        ], headings = ["Value Type", "Value Amount"], key = "Values Table")]
               ]),
                sg.Column(
                [
                    [sg.Text("Champion Wins")],
                    [sg.Table(
                        [
                        ], headings = ["Champion Name", "Status"], key = "Champion Wins Table")],
                    [sg.Text("Champions Missing")],
                    [sg.Table(
                        [
                        ], headings = ["Champion Name"], key = "Champion Missing Table")],
                    [sg.Text("Remaining: ?", key = "Remaining Wins Text")]
                ])
            ]
        ]

window = sg.Window('LOL AP', layout)
victory_state = load_victory_state()
while True:
    game_data = None
    event, values = window.read(timeout=2000)
    if event == sg.WIN_CLOSED:
        break
    if event == 'Check for Match Button':
        in_match = True
    check_lp_for_victory(game_values)
    get_items(game_values)
    read_cfg(game_values)
    display_champion_list(window)
    wins_count, total_count = display_champion_wins(window, victory_state, game_values)
    display_values(window, game_values, wins_count, total_count)
    if game_values["check_mode"] == "champion_victories":
        check_champion_victory_for_goal(victory_state, game_values)
    send_starting_champion_check()
    if in_match:
        game_data = get_game_data()
    if game_data is None:
        window["In Match Text"].update("In Match: No Match Found")
        in_match = False
    else:
        window["In Match Text"].update("In Match: In Match")
        if game_values["check_mode"] == "victories":
            handle_victory_check(game_data, game_values, victory_state)
        elif game_values["check_mode"] == "champion_victories":
            handle_champion_victory_check(game_data, victory_state)
            check_champion_victory_for_goal(victory_state, game_values)
        else:
            get_objectives_complete(game_data, game_values)

window.close()
