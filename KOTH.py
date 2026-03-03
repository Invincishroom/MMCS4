import os
import sys
from NameRenaDataMessenger import NameRenaDataMessenger
from NameDataReader import NameDataReader
from GameStateSaveLoad import GameStateSaver, GameStateLoader
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
from enum import Enum
from Color_Msg import ColorMsg, Colors
import pandas as pd
import matplotlib.pyplot as plt
import random
import numpy as np
import prettytable

class GameConfig:
    GAME_MODE = 0 # 0: Elimination; 1: Round Robin
    DEBUG = True
    ELIMINATION_ROUNDNAMES = ["Round of 32", "Round of 16", "Quarterfinals", "Semifinals", "Bronze Match", "Finals"] 
    ELIMINATION_ROUNDCOLORS = {
        "Round of 32": Colors.RED,
        "Round of 16": Colors.PURPLE,
        "Quarterfinals": Colors.BLUE,
        "Semifinals": Colors.GREEN,
        "Bronze Match": Colors.ORANGE,
        "Finals": Colors.YELLOW,
        "4th Place": Colors.CYAN,
        "3rd Place": Colors.ORANGE,
        "Runner-Up": Colors.RESET,
        "Champion": Colors.YELLOW
    }
    #IF MORE THAN 64 TEAMS, THIS NEEDS TO BE EXPANDED, BETTER TO AUTOMATE THIS IN THE FUTURE.
    RANK_POINTS = [] # To be loaded

    #POINT SYSTEM (configurable, can be set in NameRenaBattleGenerator or config file) in Round Robin, not used in Elimination mode
    WINPOINT = 160
    DRAWPOINT = 40
    LOSSPOINT = 0
    DIFFPOINT = 8
    ELIMINATIONRWD = 40
    FRATRICIDEPNT = -20
class KOTH:
    def __init__(self, gameName="KOTH", inFileName="round.txt", outFileName="result.xlsx"):
        self.gameName = gameName
        self.inFileName = inFileName
        self.outFileName = outFileName
        self.driver = webdriver.Edge() #If you want to use Chrome, change this to webdriver.Chrome() and make sure you have the appropriate driver installed

        ### CONFIGURABLE PARAMETERS (can also be set in NameRenaBattleGenerator) ###
        # IF MANUAL, seed_prefix and seed_range are ignored. You will be prompted to enter a seed when generating battle data.
        self.dataMessenger = NameRenaDataMessenger(self.driver, self.gameName, self.inFileName, self.outFileName, seed_prefix="KOTH", seed_range=1e6, seed_generation="Random")
        
        self.namedataReader = NameDataReader("Namedata.xlsx")
        self.gameStateSaver = GameStateSaver(self.gameName)
        self.gameStateLoader = GameStateLoader(self.gameName)
        self.gameState = None
        print("KOTH Initialized with game name:", self.gameName, "input file:", self.inFileName, "output file:", self.outFileName)

        self.players = {}
        self.TeamStatRef = {}
        for team, players in self.namedataReader.iter_players():
            if team not in self.players:
                self.players[team] = {}
                self.TeamStatRef[team] = players
            self.players[team][players] = Player(players, team)
        
        self.teams = list(self.players.keys())
        self.team_count = self.namedataReader.team_count
        self.player_count = self.namedataReader.player_count
        # Load game configuration from KOTH.xlsx if it exists
        config_path = os.path.join(sys.path[0], "configs", "KOTH.xlsx")
        print(f"Looking for game configuration at {config_path}")
        if os.path.exists(config_path):
            elim_config_df = pd.read_excel(config_path, sheet_name="ELIM_RANKSCORE")
            GameConfig.RANK_POINTS = elim_config_df["Points"].tolist()
            print("Loaded elimination rank points from KOTH.xlsx:", GameConfig.RANK_POINTS)
            rr_config_df = pd.read_excel(config_path, sheet_name="ROUND_ROBIN_SP")
            GameConfig.WINPOINT = rr_config_df.loc[0, "Win"]
            GameConfig.DRAWPOINT = rr_config_df.loc[0, "Draw"]
            GameConfig.LOSSPOINT = rr_config_df.loc[0, "Loss"]
            GameConfig.DIFFPOINT = rr_config_df.loc[0, "Diff"]
            GameConfig.ELIMINATIONRWD = rr_config_df.loc[0, "EliminationReward"]
            GameConfig.FRATRICIDEPNT = rr_config_df.loc[0, "FratricidePenalty"]
            print("Loaded game configuration from KOTH.xlsx")
        self.gameState = self.gameStateLoader.load_state()
        if GameConfig.GAME_MODE == 0:
            self.current_round = 1
            self.current_match = 1
            self.current_overtime = 0
        elif GameConfig.GAME_MODE == 1:
            self.round_robin_schedule = self.generate_round_robin_schedule(self.teams)
            self.current_round = 1
            self.current_match = 1
        if self.gameState is not None:
            print(f"Loaded game state for {self.gameName} with {len(self.gameState)} sheets.")
            self.recover_game_state()
        else:
            print(f"No previous game state found for {self.gameName}. Starting fresh.")


    def recover_game_state(self):
        if "GameInfo" in self.gameState:
            game_info = self.gameState["GameInfo"].iloc[0]
            self.current_round = game_info["Round"]
            self.current_match = game_info["Match"]
            self.current_overtime = game_info["Overtime"]
            print(f"Recovered Game Info: Round {self.current_round}, Match {self.current_match}, Overtime {self.current_overtime}")
        if "Players" in self.gameState:
            players_df = self.gameState["Players"]
            for _, row in players_df.iterrows():
                player_name = row["PlayerName"]
                team = row["Team"]
                if team in self.players and player_name in self.players[team]:
                    player = self.players[team][player_name]
                    player.battlescore = row["Score"]
                    player.eliminations = row["Eliminations"]
                    player.deaths = row["Deaths"]
                    player.fratricides = row["Fratricides"]
                    player.flag_captures = row["FlagCaptures"]
                    player.MVPs = row["MVPs"]
                    player.overtime_counts = row["OvertimeCounts"]
                    player.net_flags = row["NetFlags"]
                    player.tot_flags = row["TotFlags"]
                    player.team_grouping = row["TeamGrouping"]
                    player.elimination_round = row["EliminationRound"]
            print(f"Recovered Player Stats for {len(players_df)} players.")
        self.print_standings_ELIM()
        self.dataMessenger.wait_for_yes()
    def save_game_state(self):
        dict_data = {}
        dict_game_info = {"Round": self.current_round, "Match": self.current_match, "Overtime": self.current_overtime}
        dict_data["GameInfo"] = pd.DataFrame([dict_game_info])

        dict_players = {"PlayerName": [], "Team": [], "Score": [], "Eliminations": [], "Deaths": [], "Fratricides": [], "FlagCaptures": [], "MVPs": [], "OvertimeCounts": [], "NetFlags": [], "TotFlags": [], "TeamGrouping": [], "EliminationRound": []}

        for team, players in self.players.items():
            for player_name, player in players.items():
                dict_players["PlayerName"].append(player_name)
                dict_players["Team"].append(team)
                dict_players["Score"].append(player.battlescore)
                dict_players["Eliminations"].append(player.eliminations)
                dict_players["Deaths"].append(player.deaths)
                dict_players["Fratricides"].append(player.fratricides)
                dict_players["FlagCaptures"].append(player.flag_captures)
                dict_players["MVPs"].append(player.MVPs)
                dict_players["OvertimeCounts"].append(player.overtime_counts)
                dict_players["NetFlags"].append(player.net_flags)
                dict_players["TotFlags"].append(player.tot_flags)
                dict_players["TeamGrouping"].append(player.team_grouping)
                dict_players["EliminationRound"].append(player.elimination_round)
        dict_data["Players"] = pd.DataFrame(dict_players)

        self.gameStateSaver.save_state(dict_data, lst_params=[str(self.current_round), str(self.current_match), str(self.current_overtime)])
    def generate_names(self, all_players):
        results = {"PlayerName": [], "MiddleName": [], "TeamName": [], "Suffix": [], "NRTeamNumber": []}
        #Players
        for team_players in all_players:
            for player in team_players:
                results["PlayerName"].append(player.name)
                results["MiddleName"].append(player.team)
                results["TeamName"].append(player.team)
                results["Suffix"].append(None)
                results["NRTeamNumber"].append("PL"+str(self.teams.index(player.team)+1).zfill(2))
        #NPCs
        for i in range(2):
            results["PlayerName"].append("DamagePotion_"+str(i+1))
            results["MiddleName"].append(None)
            results["TeamName"].append("Utility")
            results["Suffix"].append("!")
            results["NRTeamNumber"].append("NP0"+str(i+1))
        for i in range(2):
            results["PlayerName"].append("Painter_"+str(i+1))
            results["MiddleName"].append(None)
            results["TeamName"].append("Utility")
            results["Suffix"].append("!")
            results["NRTeamNumber"].append("NP0"+str(i+3))
        for i in range(9):
            results["PlayerName"].append("Flag_"+str(i+1))
            results["MiddleName"].append(None)
            results["TeamName"].append("Flags")
            results["Suffix"].append(None)
            results["NRTeamNumber"].append("NP"+str(i+5).zfill(2))
        return results

    def game(self, team1, team2):
        all_players = [[],[]]
        all_players[0] = list(self.players[team1].values()) #Player objects stats will be updated.
        all_players[1] = list(self.players[team2].values())
        all_player_names = [player.name for team in all_players for player in team]
        flags = [-1 for i in range(9)] # -1: neutral, 0: team1 (blue), 1: team2 (red)
        game_result = (None, None) #(t1score, t2score)
        table_matchup = prettytable.PrettyTable()
        table_matchup.field_names = [ColorMsg.color_text(team1, Colors.BLUE), "VS", ColorMsg.color_text(team2, Colors.RED)]
        for player1, player2 in zip(all_players[0], all_players[1]):
            table_matchup.add_row([player1.name, "  ", player2.name])
        print(f"\n {'Round' + str(self.current_round) if GameConfig.GAME_MODE == 1 else GameConfig.ELIMINATION_ROUNDNAMES[self.current_round-1]} Game {self.current_match} {'Overtime ' + str(self.current_overtime) if GameConfig.GAME_MODE == 0 and self.current_overtime > 0 else ''}:")
        print(table_matchup)

        self.dataMessenger.wait_for_yes()

        names = self.generate_names(all_players)
        lst_params = [str(self.current_round), str(self.current_match)]
        if GameConfig.GAME_MODE == 0:
            lst_params.append(str(self.current_overtime))
        self.dataMessenger.send_data(names, lst_params = lst_params)
        data1, data2 = self.dataMessenger.read_result(lst_params = lst_params)
        location_data = [[data2["Name"][i], data2["Score"][i]] for i in range(len(data2["Name"]))]
        location_data.sort(key=lambda x: x[1], reverse=True)
        table_location = prettytable.PrettyTable()
        table_location.field_names = ["Player", "Score"]
        for name, score in location_data:
            table_location.add_row([name, score])
            if name in all_player_names:
                player_team = self.namedataReader.get_team(name)
                self.players[player_team][name].battlescore = score
        table_location.align = "l"
        print("\nLocation Data:")
        print(table_location)
        table_game = prettytable.PrettyTable()
        table_game.field_names = ["#", "Entity", "Action", "Target", "Valid", "Reason", "1", "2", "3", "4", "5", "6", "7", "8", "9"]

        def flag_status(flags):
            status = []
            for i in range(len(flags)):
                if flags[i] == -1:
                    status.append(ColorMsg.color_text("  ", Colors.BG_WHITE))
                elif flags[i] == 0:
                    status.append(ColorMsg.color_text("  ", Colors.BG_BLUE))
                elif flags[i] == 1:
                    status.append(ColorMsg.color_text("  ", Colors.BG_RED))
            return status

        def check_game_end():
            team1_alive = any(not player.eliminated for player in all_players[0])
            team2_alive = any(not player.eliminated for player in all_players[1])
            if not team1_alive and not team2_alive:
                return "Draw"
            elif not team1_alive:
                return team2
            elif not team2_alive:
                return team1
            else:
                team1_flags = sum(1 for flag in flags if flag == 0)
                team2_flags = sum(1 for flag in flags if flag == 1)
                if team1_flags >= 5:
                    return team1
                elif team2_flags >= 5:
                    return team2
                return None
        for i in range(len(data2["Name"])):
            row = []
            second_row = []
            p1, p2 = data2["Name"][i], data2["Killer"][i]
            if p1 != p1 or p2 != p2 or p1 in ["_phantom", "_zombie", "_demon"] or p2 in ["_phantom", "_zombie", "_demon"] or p1 == "nan" or p2 == "nan":
                continue
            if p1 in all_player_names and p2 in all_player_names:
                p1_team = self.namedataReader.get_team(p1)
                p2_team = self.namedataReader.get_team(p2)
                pl_1 = self.players[p1_team][p1]
                pl_2 = self.players[p2_team][p2]
                pl_1_color = Colors.BLUE if p1_team == team1 else Colors.RED
                pl_2_color = Colors.BLUE if p2_team == team1 else Colors.RED
                row.append(str(i+1))
                row.append(ColorMsg.color_text(pl_2.name, pl_2_color))
                row.append("KILL")
                row.append(ColorMsg.color_text(pl_1.name, pl_1_color))

                if pl_1.eliminated:
                    row.append("NO")
                    row.append("Target DEAD")
                elif pl_2.eliminated:
                    row.append("NO")
                    row.append("Killer DEAD")
                else:
                    if pl_1.team == pl_2.team:
                        row.append("YES")
                        row[2] = "FRATRICIDE"
                        row.append(" ")
                        self.players[p2_team][p2].fratricides += 1
                    else:
                        row.append("YES")
                        row.append(" ")
                        self.players[p2_team][p2].eliminations += 1
                    self.players[p1_team][p1].eliminated = True
                    self.players[p1_team][p1].deaths += 1
            elif p1 in all_player_names or p2 in all_player_names:
                player = p1 if p1 in all_player_names else p2
                other = p2 if p1 in all_player_names else p1
                player_team = self.namedataReader.get_team(player)
                obj = other.split("_")[0]
                obj_id = int(other.split("_")[1])
                player_loc_index = location_data.index([player, self.players[player_team][player].battlescore])
                if obj == "Flag":
                    row.append(str(i+1))
                    row.append(ColorMsg.color_text(player, Colors.BLUE if player_team == team1 else Colors.RED))
                    row.append("CAPTURE")
                    row.append(ColorMsg.color_text(other, Colors.ORANGE))
                    if self.players[player_team][player].eliminated:
                        row.append("NO")
                        row.append("Player DEAD")
                    else:
                        if flags[obj_id-1] == 0 and player_team == team1:
                            row.append("NO")
                            row.append("Already BLUE")
                        elif flags[obj_id-1] == 1 and player_team == team2:
                            row.append("NO")
                            row.append("Already RED")
                        else:
                            row.append("YES")
                            row.append(" ")
                            flags[obj_id-1] = 0 if player_team == team1 else 1
                            self.players[player_team][player].flag_captures += 1
                else:
                    row.append(str(i+1)+"_0")
                    row.append(ColorMsg.color_text(player, Colors.BLUE if player_team == team1 else Colors.RED))
                    if obj == "DamagePotion":
                        row.append("D. POTION")
                    elif obj == "Painter":
                        row.append("PAINT")
                    affected_entities = []
                    if player_loc_index >0:
                        affected_entities.append(location_data[player_loc_index-1][0])
                    if player_loc_index < len(location_data)-1:
                        affected_entities.append(location_data[player_loc_index+1][0])
                    affected_entities_text = []
                    for entity in affected_entities:
                        if entity in all_player_names:
                            entity_team = self.namedataReader.get_team(entity)
                            entity_color = Colors.BLUE if entity_team == team1 else Colors.RED
                            affected_entities_text.append(ColorMsg.color_text(entity, entity_color))
                        elif entity.startswith("Flag"):
                            affected_entities_text.append(ColorMsg.color_text(entity, Colors.ORANGE))
                        else:
                            affected_entities_text.append(entity)
                    if len(affected_entities) == 2:
                        second_row = row.copy()
                        second_row[0] = str(i+1)+"_1"
                        second_row[1] = " "
                        second_row[2] = " "
                        second_row.append(affected_entities_text[1])
                        row.append(affected_entities_text[0])
                    else:
                        row.append(affected_entities_text[0] if len(affected_entities_text)>0 else " ")
                    for j in range(len(affected_entities)):
                        target_row = row if j == 0 else second_row
                        if self.players[player_team][player].eliminated:
                            target_row.append("NO")
                            target_row.append("Player DEAD")
                        else:
                            if obj == "DamagePotion":
                                if affected_entities[j] in all_player_names:
                                    affected_team = self.namedataReader.get_team(affected_entities[j])
                                    if self.players[affected_team][affected_entities[j]].eliminated:
                                        target_row.append("NO")
                                        target_row.append("Target DEAD")
                                    else:
                                        target_row.append("YES")
                                        target_row.append(" ")
                                        self.players[affected_team][affected_entities[j]].eliminated = True
                                        self.players[affected_team][affected_entities[j]].deaths += 1
                                        if affected_team == player_team:
                                            self.players[player_team][player].fratricides += 1
                                        else:
                                            self.players[player_team][player].eliminations += 1
                                else:
                                    target_row.append("NO")
                                    target_row.append("Type Mismatch")
                            elif obj == "Painter":
                                if affected_entities[j].startswith("Flag_"):
                                    aff_flag_id = int(affected_entities[j].split("_")[1])
                                    if flags[aff_flag_id-1] == 0 and self.players[player_team][player].team == team1:
                                        target_row.append("NO")
                                        target_row.append("Already BLUE")
                                    elif flags[aff_flag_id-1] == 1 and self.players[player_team][player].team == team2:
                                        target_row.append("NO")
                                        target_row.append("Already RED")
                                    else:
                                        target_row.append("YES")
                                        target_row.append(" ")
                                        flags[aff_flag_id-1] = 0 if self.players[player_team][player].team == team1 else 1
                                        self.players[player_team][player].flag_captures += 1
                                else:
                                    target_row.append("NO")
                                    target_row.append("Type Mismatch")
            else:
                if (p1.startswith("Flag_") and p2.startswith("Painter_")) or (p2.startswith("Flag_") and p1.startswith("Painter_")):
                    flag = p1 if p1.startswith("Flag_") else p2
                    painter = p2 if p1.startswith("Flag_") else p1
                    flag_id = int(flag.split("_")[1])
                    row.append(str(i+1))
                    row.append(ColorMsg.color_text(painter, Colors.BLUE if self.namedataReader.get_team(painter) == team1 else Colors.RED))
                    row.append("RESET")
                    row.append(ColorMsg.color_text(flag, Colors.ORANGE))
                    row.append("YES")
                    row.append(" ")
                    flags[flag_id-1] = -1
                else:
                    row = []
                    second_row = []
            if len(row) > 0:
                row.extend(flag_status(flags))
                table_game.add_row(row)
            if len(second_row) > 0:
                second_row.extend(flag_status(flags))
                table_game.add_row(second_row)
            if check_game_end() is not None:
                break
        print("\nGame Log:")
        print(table_game)
        if check_game_end() is not None:
            print("Game Ended due to Victory Condition. Winner: ", check_game_end())
            
            print("Player Status:")
            table_status = prettytable.PrettyTable()
            table_status.field_names = ["Player", "Team", "Status", "Eliminations", "Fratricides", "Flag Captures"]
            for team in all_players:
                if team[0].team == team1:
                    team_color = Colors.BLUE
                else:
                    team_color = Colors.RED
                for player in team:
                    status = "ELIMINATED" if player.eliminated else "ALIVE"
                    table_status.add_row([ColorMsg.color_text(player.name, team_color), ColorMsg.color_text(player.team, team_color), status, player.eliminations, player.fratricides, player.flag_captures])
            team1_alive = any(not player.eliminated for player in all_players[0])
            team2_alive = any(not player.eliminated for player in all_players[1])
            if check_game_end() == team1 and not team2_alive:
                print("All Opponents Eliminated:", f"{ColorMsg.color_text(team1, Colors.BLUE)} 6 - 0 {ColorMsg.color_text(team2, Colors.RED)}")
                game_result = (6, 0)
            elif check_game_end() == team2 and not team1_alive:
                print("All Opponents Eliminated:", f"{ColorMsg.color_text(team1, Colors.BLUE)} 0 - 6 {ColorMsg.color_text(team2, Colors.RED)}")
                game_result = (0, 6)
            else:
                game_result = (6, 0) if flags.count(0) >= 5 else (0, 6)
                print("5 Flags Captured: ", f"{ColorMsg.color_text(team1, Colors.BLUE)} {game_result[0]} - {game_result[1]} {ColorMsg.color_text(team2, Colors.RED)}")
            print(table_status)        
        else:
            team1_flags = sum(1 for flag in flags if flag == 0)
            team2_flags = sum(1 for flag in flags if flag == 1)
            if team1_flags > team2_flags:
                print("Game ended due to time limit. Winner: ", ColorMsg.color_text(team1, Colors.BLUE))
            elif team2_flags > team1_flags:
                print("Game ended due to time limit. Winner: ", ColorMsg.color_text(team2, Colors.RED))
            else:
                print("Game ended due to time limit. DRAW.")
            table_status = prettytable.PrettyTable()
            table_status.field_names = ["Player", "Team", "Status", "Eliminations", "Fratricides", "Flag Captures"]
            for team in all_players:
                if team[0].team == team1:
                    team_color = Colors.BLUE
                else:
                    team_color = Colors.RED
                for player in team:
                    status = "ELIMINATED" if player.eliminated else "ALIVE"
                    table_status.add_row([ColorMsg.color_text(player.name, team_color), ColorMsg.color_text(player.team, team_color), status, player.eliminations, player.fratricides, player.flag_captures])
            print("Final Point status: ", f"{ColorMsg.color_text(team1, Colors.BLUE)} {flags.count(0)} - {flags.count(1)} {ColorMsg.color_text(team2, Colors.RED)}")
            print(table_status)
            game_result = (flags.count(0), flags.count(1))
        mvps = [None, None]
        mvp_scores = [float("-inf"), float("-inf")]
        for i in range(2):
            for player in all_players[i]:
                player_mvp_score = player.eliminations * 5 - player.deaths * 3 + player.flag_captures * 6 - player.fratricides * 4 + player.battlescore / 1000
                if player_mvp_score > mvp_scores[i]:
                    mvps[i] = player.name
                    mvp_scores[i] = player_mvp_score
        if game_result[0] > game_result[1]:
            print(f"MVP: {ColorMsg.color_text(mvps[0], Colors.BLUE)} with performance score {round(mvp_scores[0], 3)}")
        elif game_result[1] > game_result[0]:
            print(f"MVP: {ColorMsg.color_text(mvps[1], Colors.RED)} with performance score {round(mvp_scores[1], 3)}")
        else:
            print(f"BLUE MVP: {ColorMsg.color_text(mvps[0], Colors.BLUE)} with performance score {round(mvp_scores[0], 3)}")
            print(f"RED MVP: {ColorMsg.color_text(mvps[1], Colors.RED)} with performance score {round(mvp_scores[1], 3)}")
        self.dataMessenger.wait_for_yes()
        return game_result
    def round_robin_tournament(self): #TODO
        pass

    def generate_round_robin_schedule(self, teams):
        """Generate a round-robin tournament schedule using the rotating table method."""
        n = len(teams)
        teams_list = list(teams)
        
        # If odd number of teams, add a bye
        if n % 2 == 1:
            teams_list.append("BYE")
            n += 1
        
        schedule = []
        
        # Generate n-1 rounds
        for round_num in range(n - 1):
            round_matches = []
            for i in range(n // 2):
                home = teams_list[i]
                away = teams_list[n - 1 - i]
                round_matches.append((home, away))
            schedule.append(round_matches)
            
            # Rotate teams for next round (keep first team fixed)
            teams_list = [teams_list[0]] + [teams_list[-1]] + teams_list[1:-1]
        
        print("Generated round robin schedule:")
        for round_num, matches in enumerate(schedule, 1):
            print(f"Round {round_num}:")
            for home, away in matches:
                print(f"  {home} vs {away}")
        
        return schedule
    
    def elimination_tournament(self):
        while self.current_round <= len (GameConfig.ELIMINATION_ROUNDNAMES):
            team_matchups = []
            for i in range(len(self.teams)):
                if self.players[self.teams[i]][self.TeamStatRef[self.teams[i]]].team_grouping == GameConfig.ELIMINATION_ROUNDNAMES[self.current_round-1]:
                    team_matchups.append(self.teams[i])
            if len(team_matchups) % 2 == 1:
                team_matchups.append("BYE")
            table_matchups = prettytable.PrettyTable()
            table_matchups.field_names = ["Match #", "BLUE", "RED"]
            for i in range(0, len(team_matchups), 2):
                table_matchups.add_row([str(i//2+1), ColorMsg.color_text(team_matchups[i], Colors.BLUE), ColorMsg.color_text(team_matchups[i+1], Colors.RED)])
            print(f"\n{GameConfig.ELIMINATION_ROUNDNAMES[self.current_round-1]} Matchups:")
            print(table_matchups)
            while self.current_match <= len(team_matchups) // 2:
                team1 = team_matchups[(self.current_match-1)*2]
                team2 = team_matchups[(self.current_match-1)*2+1]
                while True:
                    t1_points, t2_points = self.game(team1, team2)
                    _teams = [team1, team2]
                    _points = [t1_points, t2_points]
                    for j in range(2):
                        for player in self.players[_teams[j]].values():
                            player.tot_flags += _points[j]
                            player.net_flags += (_points[j] - _points[1-j])
                    if t1_points == t2_points:
                        print("TIE! Starting Overtime ", self.current_overtime+1)
                        self.current_overtime += 1
                        for j in range(2):
                            for player in self.players[_teams[j]].values():
                                player.overtime_counts += 1
                                player.RESET_GAME()
                        self.save_game_state()
                    else:
                        break
                self.current_match += 1
                self.current_overtime = 0
                self.save_game_state()
            print(f"\n{GameConfig.ELIMINATION_ROUNDNAMES[self.current_round-1]} completed.")
            for j in range(0, len(team_matchups), 2):
                team1 = team_matchups[j]
                team2 = team_matchups[j+1]
                t1_points = np.mean(list(player.tot_flags for player in self.players[team1].values()))
                t2_points = np.mean(list(player.tot_flags for player in self.players[team2].values()))
                winner = team1 if t1_points > t2_points else team2
                loser = team2 if winner == team1 else team1
                if self.current_round in range(1, 4): #Rounds of 32, 16, QF
                    for player in self.players[loser].values():
                        player.elimination_round = self.current_round
                        player.team_grouping = GameConfig.ELIMINATION_ROUNDNAMES[self.current_round-1]
                    for player in self.players[winner].values():
                        player.team_grouping = GameConfig.ELIMINATION_ROUNDNAMES[self.current_round]
                        player.elimination_round = self.current_round + 1
                        player.RESET_ELIM_ROUND()
                elif self.current_round == 4: #SF
                    for player in self.players[loser].values():
                        player.elimination_round = self.current_round
                        player.team_grouping = "Bronze Match"
                        player.RESET_ELIM_ROUND()
                    for player in self.players[winner].values():
                        player.team_grouping = "Finals"
                        player.elimination_round = self.current_round + 200
                        player.RESET_ELIM_ROUND()
                elif self.current_round == 5: #Bronze
                    for player in self.players[loser].values():
                        player.elimination_round = self.current_round
                        player.team_grouping = "4th Place"
                    for player in self.players[winner].values():
                        player.elimination_round = self.current_round + 100
                        player.team_grouping = "3rd Place"
                elif self.current_round == 6: #Finals
                    for player in self.players[loser].values():
                        player.elimination_round = self.current_round + 200
                        player.team_grouping = "Runner-up"
                    for player in self.players[winner].values():
                        player.elimination_round = self.current_round + 300
                        player.team_grouping = "Champion"
            self.print_round_summary_ELIM(team_matchups)
            self.print_standings_ELIM()
            self.current_round += 1
            self.current_match = 1
            self.current_overtime = 0
            self.save_game_state()
                
    def print_round_summary_ELIM(self, team_matchups):
        print(f"\n{GameConfig.ELIMINATION_ROUNDNAMES[self.current_round-1]} Summary:")
        table_summary = prettytable.PrettyTable()
        table_summary.field_names = ["Match #", "BLUE", "BLUEPt", "RED", "REDPt", "Winner", "Overtimes"]
        for i in range(0, len(team_matchups), 2):
            team1 = team_matchups[i]
            team2 = team_matchups[i+1]
            t1_points = np.mean(list(player.tot_flags for player in self.players[team1].values()))
            t2_points = np.mean(list(player.tot_flags for player in self.players[team2].values()))
            winner = team1 if t1_points > t2_points else team2
            overtimes = self.players[team1][self.TeamStatRef[team1]].overtime_counts
            table_summary.add_row([str(i//2+1), ColorMsg.color_text(team1, Colors.BLUE), t1_points, ColorMsg.color_text(team2, Colors.RED), t2_points, ColorMsg.color_text(winner, Colors.GREEN), overtimes])
        print(table_summary)
        
    def print_standings_ELIM(self, export_excel=False):
        print("\nCurrent Standings:")
        table_standings = prettytable.PrettyTable()
        table_standings.field_names = ["Rank", "Team", "Result", "Match Result", "Battlepoint Sum", "Player1", "Player2", "Player3", "Player4", "Points"]
        _rows = []
        for team in self.teams:
            _row = []
            _row.append(team)
            _row.append(self.players[team][self.TeamStatRef[team]].team_grouping)
            _row.append(f"{self.players[team][self.TeamStatRef[team]].tot_flags} - {self.players[team][self.TeamStatRef[team]].net_flags * -1 + self.players[team][self.TeamStatRef[team]].tot_flags} {f'[OT{self.players[team][self.TeamStatRef[team]].overtime_counts}]' if self.players[team][self.TeamStatRef[team]].overtime_counts > 0 else ''}") 
            _row.append(sum(player.battlescore for player in self.players[team].values()))
            for player in self.players[team].values():
                _row.append(player.name)
            _rows.append((_row, (self.players[team][self.TeamStatRef[team]].elimination_round, self.players[team][self.TeamStatRef[team]].tot_flags, self.players[team][self.TeamStatRef[team]].net_flags, self.players[team][self.TeamStatRef[team]].overtime_counts, sum(player.battlescore for player in self.players[team].values())))) #Sort by elimination round, then net flags, then total flags, then overtimes, then battlepoints
        _rows.sort(key=lambda x: (x[1][0], x[1][3], x[1][2], x[1][1], x[1][4]), reverse=True)
        for i, (row, _) in enumerate(_rows):
            row.insert(0, i+1)
            
        for i, (row, _) in enumerate(_rows):
            row.append(GameConfig.RANK_POINTS[i] if (row[3].strip() != "0 - 0" and row[2].strip() != "Bronze Match") else "TBD")

        for i, (row, _) in enumerate(_rows):
            table_standings.add_row(row)
        if export_excel:
            df_standings = pd.DataFrame([row[0][1:] for row in _rows], columns=table_standings.field_names[1:])
            saver = GameStateSaver("KOTH")
            saver.save_state({"Standings": df_standings}, lst_params=["Final Standings"])
        
        for (i, (row, _)) in enumerate(_rows):
            rowColor = GameConfig.ELIMINATION_ROUNDCOLORS[row[2]] if row[2] in GameConfig.ELIMINATION_ROUNDCOLORS else Colors.RESET
            for j in range(len(row)):
                row[j] = ColorMsg.color_text(str(row[j]), rowColor)
        table_standings = prettytable.PrettyTable()
        table_standings.field_names = ["Rank", "Team", "Result", "Match Result", "Battlepoint Sum", "Player1", "Player2", "Player3", "Player4", "Points"]
        for (i, (row, _)) in enumerate(_rows):
            table_standings.add_row(row)
        print(table_standings)


class Player:
    def __init__(self, name, team):
        self.name = name
        self.team = team
        #Only matters in round robin
        self.score = 0
        self.eliminations = 0
        self.deaths = 0
        self.fratricides = 0
        self.flag_captures = 0
        self.MVPs = 0

        #Only matters in elimination
        self.overtime_counts = 0
        self.net_flags = 0
        self.tot_flags = 0
        self.battlescore = 0
        self.team_grouping = GameConfig.ELIMINATION_ROUNDNAMES[0] if GameConfig.GAME_MODE == 0 else None #DEBUG
        self.elimination_round = 0 

        #Only matters in this game
        self.eliminated = False
    def RESET_GAME(self):
        self.eliminated = False
        if GameConfig.GAME_MODE == 0:
            self.score = 0
            self.eliminations = 0 
            self.deaths = 0
            self.fratricides = 0
            self.flag_captures = 0
            self.battlescore = 0

    def RESET_ELIM_ROUND(self):
        self.RESET_GAME()
        self.overtime_counts = 0
        self.net_flags = 0
        self.tot_flags = 0

    

if __name__ == "__main__":
    koth = KOTH()
    koth.elimination_tournament()
    koth.print_standings_ELIM(export_excel=True)
