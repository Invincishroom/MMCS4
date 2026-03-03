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
class GameConfig(Enum): #CONSTANTS
    GAME = 3
    MAX_LIFE = 2
    MAX_ROUND = 20
    CRUSHER_MAX_DISTANCE = 50
    DEBUG = True

class SpecialRound: #CONSTANTS
    NONE = -1
    SWEEPER = 0
    CROSS = 1
    CRUSHER = 2
    SHRINK = 3
    NAMES = {
        NONE: "Wall",
        SWEEPER: "Sweeper",
        CROSS: "Cross",
        CRUSHER: "Crusher",
        SHRINK: "Shrink"
    }

class WallDirection: #CONSTANTS
    UP = 0
    DOWN = 1
    LEFT = 2
    RIGHT = 3
    ALL = 4
    NONE = 5
    SYMBOLS = {
        UP: "↑",
        DOWN: "↓",
        LEFT: "←",
        RIGHT: "→",
        ALL: "",
        NONE: ""
    }
class HITW_NEW:
    def __init__(self, gameName="HITW", inFileName="round.txt", outFileName="result.xlsx"):
        self.gameName = gameName
        self.inFileName = inFileName
        self.outFileName = outFileName
        self.driver = webdriver.Edge()
        self.dataMessenger = NameRenaDataMessenger(self.driver, self.gameName, self.inFileName, self.outFileName)
        self.game = 1
        self.round = 1
        self.game_rounds = [0 for _ in range(GameConfig.GAME.value)] # Game rounds for each game
        self.namedataReader = NameDataReader("Namedata.xlsx")
        self.gameStateSaver = GameStateSaver(self.gameName)
        self.gameState = None
        self.gameStateLoader = GameStateLoader(self.gameName)
        self.specialRound = SpecialRound.NONE
        self.lastWinnerScore = 0
        self.walls = None
        self.wallcount = 0
        self.update_walls()
        self.rankscores = self.load_rankscore_config()
        
        print(f"HITW_NEW initialized with gameName: {self.gameName}, inFileName: {self.inFileName}, outFileName: {self.outFileName}")

        self.players = {}
        for team, players in self.namedataReader.iter_players():
            if team not in self.players:
                self.players[team] = {}
            self.players[team][players] = Player(players, team)
        
        self.teams = list(self.players.keys())
        self.team_count = self.namedataReader.team_count
        self.player_count = self.namedataReader.player_count

        self.gameState = self.gameStateLoader.load_state()
        if self.gameState is not None:
            print(f"Loaded game state for {self.gameName} with {len(self.gameState)} sheets.")
            self.recover_game_state()
        else:
            print(f"No previous game state found for {self.gameName}. Starting fresh.")
        
    def recover_game_state(self):
        game_info = self.gameState["Game_Info"].iloc[0]
        self.game = game_info["Game"]
        self.round = game_info["Round"]
        self.lastWinnerScore = game_info["LastWinnerScore"]
        self.specialRound = game_info["SpecialRound"]
        self.wallcount = game_info["WallCount"]
        self.game_rounds = [game_info[f"GameRound_{i+1}"] for i in range(GameConfig.GAME.value)]

        walls_data = self.gameState["Walls"]
        self.wallcount = len(walls_data)
        self.walls = [Wall(row["Index"]) for _, row in walls_data.iterrows()]
        for i in range(self.wallcount):
            self.walls[i].set_direction(walls_data.iloc[i]["Direction"])
            self.walls[i].roundscore = walls_data.iloc[i]["RoundScore"]
        
        player_overall_data = self.gameState["Player_Overall"]
        for _, row in player_overall_data.iterrows():
            team = row["Team"]
            player_name = row["Player"]
            if team not in self.players:
                raise ValueError(f"Team {team} not found in players data. Check Namedata.xlsx or if you are using saves from another game.")
            if player_name not in self.players[team]:
                raise ValueError(f"Player {player_name} not found in team {team}. Check Namedata.xlsx or if you are using saves from another game.")
            player = self.players[team][player_name]
            player.game_points = [row["GamePoints1"], row["GamePoints2"], row["GamePoints3"]]
            player.game_rank = [row["GameRank1"], row["GameRank2"], row["GameRank3"]]
            player.survived_rounds = [row["SurvivedRounds1"], row["SurvivedRounds2"], row["SurvivedRounds3"]]

        
        player_round_data = self.gameState["Player_Round"]
        for _, row in player_round_data.iterrows():
            team = row["Team"]
            player_name = row["Player"]
            if team not in self.players:
                raise ValueError(f"Team {team} not found in players data. Check Namedata.xlsx or if you are using saves from another game.")
            if player_name not in self.players[team]:
                raise ValueError(f"Player {player_name} not found in team {team}. Check Namedata.xlsx or if you are using saves from another game.")
            player = self.players[team][player_name]
            player.life = row["Life"]
            player.rank = row["Rank"]
            player.point = row["Point"]
            player.survived_round = row["SurvivedRound"]
            player.roundscore = row["RoundScore"]
            player.alive = row["Alive"]
        
        player_round_point_history = self.gameState["Round_Point_History"]
        for _, row in player_round_point_history.iterrows():
            team = row["Team"]
            player_name = row["Player"]
            if team not in self.players:
                raise ValueError(f"Team {team} not found in players data. Check Namedata.xlsx or if you are using saves from another game.")
            if player_name not in self.players[team]:
                raise ValueError(f"Player {player_name} not found in team {team}. Check Namedata.xlsx or if you are using saves from another game.")
            player = self.players[team][player_name]
            for i in range(GameConfig.GAME.value):
                _rounds = self.game_rounds[i]
                if _rounds == 0: continue
                for j in range(_rounds):
                    player.point_history.append(row[f"G_{i+1}_Round_{j+1}"])
        print(f"Recovered game state for {self.gameName}: Game {self.game}, Round {self.round}, Last Winner Score {self.lastWinnerScore}, Special Round {self.specialRound}, Wall Count {self.wallcount}")
        if GameConfig.DEBUG.value:
            self.print_gamestate()
    def save_game_state(self):
        dict_data = {}
        dict_player_overall = {"Team": [], "Player": [], "GamePoints1":[], "GamePoints2":[], "GamePoints3":[],
                                "GameRank1":[], "GameRank2":[], "GameRank3":[], "SurvivedRounds1":[], "SurvivedRounds2":[], "SurvivedRounds3":[]}

        for team, players in self.players.items():
            for player_name, player in players.items():
                dict_player_overall["Team"].append(team)
                dict_player_overall["Player"].append(player.name)
                dict_player_overall["GamePoints1"].append(player.game_points[0])
                dict_player_overall["GamePoints2"].append(player.game_points[1])
                dict_player_overall["GamePoints3"].append(player.game_points[2])
                dict_player_overall["GameRank1"].append(player.game_rank[0])
                dict_player_overall["GameRank2"].append(player.game_rank[1])
                dict_player_overall["GameRank3"].append(player.game_rank[2])
                dict_player_overall["SurvivedRounds1"].append(player.survived_rounds[0])
                dict_player_overall["SurvivedRounds2"].append(player.survived_rounds[1])
                dict_player_overall["SurvivedRounds3"].append(player.survived_rounds[2])
        dict_data["Player_Overall"] = pd.DataFrame(dict_player_overall)

        dict_player_round = {"Team": [], "Player": [], "Life": [], "Rank": [], "Point": [], "SurvivedRound": [], "RoundScore": [], "Alive": []}
        for team, players in self.players.items():
            for player_name, player in players.items():
                dict_player_round["Team"].append(team)
                dict_player_round["Player"].append(player.name)
                dict_player_round["Life"].append(player.life)
                dict_player_round["Rank"].append(player.rank)
                dict_player_round["Point"].append(player.point)
                dict_player_round["SurvivedRound"].append(player.survived_round)
                dict_player_round["RoundScore"].append(player.roundscore)
                dict_player_round["Alive"].append(player.alive)
        dict_data["Player_Round"] = pd.DataFrame(dict_player_round)

        dict_round_point_history = {"Team": [], "Player": []}
        for i in range(GameConfig.GAME.value):
            _rounds = self.game_rounds[i]
            if _rounds == 0: continue
            for j in range(_rounds):
                dict_round_point_history[f"G_{i+1}_Round_{j+1}"] = []
        for team, players in self.players.items():
            for player_name, player in players.items():
                dict_round_point_history["Team"].append(team)
                dict_round_point_history["Player"].append(player.name)
                for i in range(GameConfig.GAME.value):
                    _rounds = self.game_rounds[i]
                    if _rounds == 0: continue
                    for j in range(_rounds):
                        dict_round_point_history[f"G_{i+1}_Round_{j+1}"].append(player.point_history[sum(self.game_rounds[:i]) + j if i>0 else j]) #Save round scores for each game
        dict_data["Round_Point_History"] = pd.DataFrame(dict_round_point_history)
        dict_walls = {"Index": [], "Direction": [], "RoundScore": []}
        for wall in self.walls:
            dict_walls["Index"].append(wall.index)
            dict_walls["Direction"].append(wall.direction)
            dict_walls["RoundScore"].append(wall.roundscore)
        dict_data["Walls"] = pd.DataFrame(dict_walls)

        dict_game_info = {"Game": [], "Round": [], "LastWinnerScore": [], "SpecialRound": [], "WallCount": []}
        dict_game_info["Game"].append(self.game)
        dict_game_info["Round"].append(self.round)
        dict_game_info["LastWinnerScore"].append(self.lastWinnerScore)
        dict_game_info["SpecialRound"].append(self.specialRound)
        dict_game_info["WallCount"].append(self.wallcount)
        for i in range(GameConfig.GAME.value):
            dict_game_info["GameRound_"+str(i+1)] = self.game_rounds[i]
        dict_data["Game_Info"] = pd.DataFrame(dict_game_info)
        self.gameStateSaver.save_state(dict_data)

    def update_walls(self):
        self.wallcount = self.round + 2
        if self.round%3 == 0:
            self.specialRound = self.lastWinnerScore%4
        else:
            self.specialRound = SpecialRound.NONE
        if GameConfig.DEBUG.value and self.round > 1:
            self.specialRound = random.choice([SpecialRound.SWEEPER, SpecialRound.CROSS, SpecialRound.CRUSHER, SpecialRound.SHRINK])
        
        if self.specialRound != SpecialRound.NONE:
            ColorMsg.print_multiple_colored(
                ["Special Round activated:", SpecialRound.NAMES[self.specialRound]],
                [Colors.RESET, Colors.YELLOW]
            )
        match self.specialRound:
            case SpecialRound.SWEEPER:
                self.wallcount = self.round +6
                ColorMsg.print_multiple_colored(
                    ["Sweeper walls!", "All walls are moving", "LEFT", "and are", "ON THE SAME TEAM", "."],
                    [Colors.RESET, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET]
                )
            case SpecialRound.CROSS:
                self.wallcount = self.round +2
                ColorMsg.print_multiple_colored(
                    ["Cross walls!", "They are coming from", "ALL DIRECTIONS!", "Watch out!"],
                    [Colors.RESET, Colors.RESET, Colors.YELLOW, Colors.RESET]
                )
            case SpecialRound.CRUSHER:
                self.wallcount = 2*(self.round +2) 
                ColorMsg.print_multiple_colored(
                    ["Crusher walls!", "Avoid getting", "TOO CLOSE", " to them or you will get crushed!"],
                    [Colors.RESET, Colors.RESET, Colors.YELLOW, Colors.RESET]
                )
            case SpecialRound.SHRINK:
                self.wallcount = max(2, min(8, len(self.get_surviving_players()) // 4))
                ColorMsg.print_multiple_colored(
                    ["The arena is shrinking!", "Beware of disappearing blocks under your feet!"],
                    [Colors.RESET, Colors.YELLOW]
                )
            case SpecialRound.NONE:
                self.wallcount = self.round + 2
        _walls = [Wall(i+1) for i in range(self.wallcount)]
        match self.specialRound:
            case SpecialRound.SWEEPER:
                for i in range(self.wallcount):
                    _walls[i].set_direction(WallDirection.LEFT)
            case SpecialRound.CROSS:
                for i in range(self.wallcount):
                    _walls[i].set_direction(WallDirection.ALL)
            case SpecialRound.CRUSHER:
                for i in range(self.wallcount):
                    _walls[i].set_direction(WallDirection.NONE)
            case _:
                if self.walls is not None:
                    for i in range(len(self.walls)):
                        if i < self.wallcount:
                            _walls[i].set_direction(self.walls[i].map_direction())
                        else: break
        self.walls = _walls

    def get_surviving_players(self):
        surviving_players = []
        for team, players in self.players.items():
            for player_name, player in players.items():
                if player.is_alive():
                    surviving_players.append(player.name)
        return surviving_players

    def load_rankscore_config (self):
        content = pd.read_excel(os.path.join(sys.path[0], "configs", "HITW.xlsx"), sheet_name="Rankscores")
        return content
    
    def generate_names(self):
        results = {"PlayerName": [], "MiddleName": [], "TeamName": [], "Suffix": [], "NRTeamNumber": []}
        #Players
        player_index = 1
        for team, players in self.players.items():
            for player_name, player in players.items():
                if not player.is_alive():
                    continue
                results["PlayerName"].append(player.name)
                results["MiddleName"].append(player.team)
                results["TeamName"].append(player.team)
                results["Suffix"].append(None)
                results["NRTeamNumber"].append("PL"+str(player_index).zfill(2))
                player_index += 1
        #Walls
        for i in range(self.wallcount):
            wall = self.walls[i]
            results["PlayerName"].append(SpecialRound.NAMES[self.specialRound]+"_"+str(wall.index)+WallDirection.SYMBOLS[wall.direction])
            results["MiddleName"].append("HITW")
            results["TeamName"].append("HITW")
            results["Suffix"].append("!" if self.specialRound == SpecialRound.SWEEPER else None)
            if self.specialRound == SpecialRound.SWEEPER:
                results["NRTeamNumber"].append("NP01")
            else:
                results["NRTeamNumber"].append("NP"+str(wall.index).zfill(2))
        return results
    def Game(self):
        if self.gameState is None:
            # Initialize game state
            self.round = 1
            self.specialRound = SpecialRound.NONE
            self.lastWinnerScore = 0
            self.update_walls()
            for team, players in self.players.items():
                for player_name, player in players.items():
                    player.reset_round()
        print(f"Starting game {self.game} with {self.player_count} players and {self.team_count} teams.")
        while(not self.check_game_end()):
            self.Round()
            self.round += 1
            self.game_rounds[self.game-1] += 1
            self.print_gamestate()
            self.update_walls()
            self.save_game_state()
        print(f"Game {self.game} ended after {self.round-1} rounds.")
        print("Winner(s):")
        lst_winners = []
        for team, players in self.players.items():
            for player_name, player in players.items():
                if player.is_alive():
                    player.rank = 1
                    player.point = self.rankscores.loc[0, "Score"]
                    player.survived_round = self.round
                player.update_stat(self.game)
                if player.rank == 1:
                    lst_winners.append([player_name, team])
        for winner_name, winner_team in lst_winners:
            ColorMsg.print_multiple_colored(
                [f"{winner_name:^15}", "from", f"{winner_team:^20}"],
                [Colors.YELLOW, Colors.RESET, Colors.YELLOW]
            )

    def Round(self):
        data1, data2 = self.battle()
        self.calculate_roundscore(data2)
        lst_messages = self.calculate_damage(data2)
        lst_messages += self.eliminate_players()
        self.lastWinnerScore = data2.iloc[0]["Score"]
        for message in lst_messages:
            print(message)
        self.dataMessenger.wait_for_yes()
    def calculate_roundscore(self, data2):
        for i in range(len(data2)):
            player_name = data2.iloc[i]["Name"]
            player_score = int(data2.iloc[i]["Score"])
            if player_name is None: 
                continue
            if player_name in self.namedataReader.players:
                self.players[self.namedataReader.get_team(player_name)][player_name].roundscore = player_score
            elif Wall.getWallindex(player_name) is not None:
                wall_index = Wall.getWallindex(player_name)
                if wall_index is not None and wall_index < len(self.walls):
                    self.walls[wall_index].roundscore = player_score
            else:
                continue
        if GameConfig.DEBUG.value:
            for team, players in self.players.items():
                for player_name, player in players.items():
                    print(f"DEBUG: {player_name} from {team} has round score: {player.roundscore}")
    def calculate_damage(self, data2):
        lst_messages = []
        #dict_damages format: {player_name: [source1, source2, ...]}
        lst_messages += self.calculate_damage_from_wall("Name", data2)
        lst_messages += self.calculate_damage_from_wall("Killer", data2)
        match self.specialRound:
            case SpecialRound.SWEEPER:
                pass # Sweeper wall already handled in calculate_damage_from_wall
            case SpecialRound.CROSS:
                pass # Cross wall already handled in calculate_damage_from_wall
            case SpecialRound.CRUSHER:
                lst_wall_rankscores = []
                for i in range(self.wallcount):
                    lst_wall_rankscores.append([i, self.walls[i].roundscore])
                lst_wall_rankscores.sort(key=lambda x: x[1], reverse=True)
                for i in range(self.wallcount-1):
                    wall1 = self.walls[lst_wall_rankscores[i][0]]
                    wall2 = self.walls[lst_wall_rankscores[i+1][0]]
                    score1 = lst_wall_rankscores[i][1]
                    score2 = lst_wall_rankscores[i+1][1]
                    if abs(score1 - score2) > GameConfig.CRUSHER_MAX_DISTANCE.value:
                        continue
                    affected_players = []
                    for team, players in self.players.items():
                        for player_name, player in players.items():
                            if player.is_alive() and player.roundscore < max(score1, score2) and player.roundscore > min(score1, score2):
                                affected_players.append([player_name, team])
                    for [player_name, team] in affected_players:
                        self.players[team][player_name].life -= 1
                        wall1_name = SpecialRound.NAMES[self.specialRound] + "_" + str(wall1.index)
                        wall2_name = SpecialRound.NAMES[self.specialRound] + "_" + str(wall2.index)
                        lst_messages.append(self.generate_death_message(player_name, team, wall1_name, self.players[team][player_name].life, wall2_name))   
            case SpecialRound.SHRINK:
                lst_wall_rankscores = []
                for i in range(self.wallcount):
                    lst_wall_rankscores.append(self.walls[i].roundscore)
                max_score = max(lst_wall_rankscores)
                min_score = min(lst_wall_rankscores)
                for team, players in self.players.items():
                    for player_name, player in players.items():
                        if player.is_alive() and (player.roundscore > max_score or player.roundscore < min_score):
                            player.life -= 1
                            wall_name = "Void"
                            lst_messages.append(self.generate_death_message(player_name, team, wall_name, player.life))
            case SpecialRound.NONE:
                pass
        return lst_messages
    def eliminate_players(self):
        lst_messages = []
        players_to_eliminate = []
        for team, players in self.players.items():
            for player_name, player in players.items():
                if not player.is_alive():
                    continue
                if player.life <= 0:
                    players_to_eliminate.append((player_name, team, player.life, player.roundscore))
        alive_players = self.get_surviving_players()
        alive_players_count = len(alive_players)
        if not players_to_eliminate:
            lst_messages.append(ColorMsg.return_colored_texts(
                ["No players eliminated this round."],
                [Colors.GREEN]
            ))
        else:
            players_to_eliminate.sort(key=lambda x: (x[2], x[3]))  # Sort by life and roundscore, lowest are eliminated first
            for player_name, team, life, roundscore in players_to_eliminate:
                self.players[team][player_name].rank = alive_players_count
                self.players[team][player_name].point = self.rankscores.loc[alive_players_count-1, "Score"]
                lst_messages.append(ColorMsg.return_colored_texts(
                    [player_name, "from", team, "was eliminated in rank", str(alive_players_count), "."],
                    [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET]
                ))
                self.players[team][player_name].update_stat(self.game)
                alive_players_count -= 1
        for team, players in self.players.items():
            for player_name, player in players.items():
                if player.is_alive(): #Update rank and points for surviving players
                    player.rank = alive_players_count
                    player.point = self.rankscores.loc[alive_players_count-1, "Score"]
                    player.survived_round = self.round
                player.update_stat(self.game)
        if GameConfig.DEBUG.value:
            for team, players in self.players.items():
                for player_name, player in players.items():
                    print(f"DEBUG: {player_name} from {team} has rank: {player.rank}, point: {player.point}, life: {player.life}, roundscore: {player.roundscore}", end= '')
                    print(f", survived_round: {player.survived_round}, alive: {player.alive}", end = '')
                    print(f", game_scores: {player.game_points}, game_rank: {player.game_rank}, point_history: {player.point_history}")
        return lst_messages
    def calculate_damage_from_wall(self, column_name, data2):
        #column name can be "Name" or "Killer"
        lst_message=[]
        for i in range(len(data2)):
            cur_name = data2.iloc[i][column_name]
            wall_index = Wall.getWallindex(cur_name)
            if wall_index is None:
                continue
            damage = self.walls[wall_index].do_damage(data2, column_name, i)
            if self.walls[wall_index].direction == WallDirection.ALL:
                for _damage in damage:
                    if _damage is None:
                        continue
                    victim_name = _damage[0]
                    wall_name = SpecialRound.NAMES[self.specialRound] + "_" + str(_damage[1])
                    if victim_name not in self.namedataReader.players:
                        continue
                    victim_team = self.namedataReader.get_team(victim_name)
                    self.players[victim_team][victim_name].life -= 1
                    lst_message.append(self.generate_death_message(victim_name, victim_team, wall_name, self.players[victim_team][victim_name].life))
            else:
                if damage is None:
                    continue
                victim_name = damage[0]
                wall_name = SpecialRound.NAMES[self.specialRound] + "_" + str(damage[1])
                if victim_name not in self.namedataReader.players:
                    continue
                victim_team = self.namedataReader.get_team(victim_name)
                self.players[victim_team][victim_name].life -= 1
                lst_message.append(self.generate_death_message(victim_name, victim_team, wall_name, self.players[victim_team][victim_name].life))
        return lst_message
    def print_gamestate(self):
        if not GameConfig.DEBUG.value:
            os.system("cls" if os.name == "nt" else "clear")
        self.construct_player_rank_history()
        self.reconstruct_team_point_history()
        self.construct_team_rank_history()
        #1. Print info of current game (lives)
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.axis("off")
        teams = [[team] for team in self.players.keys()]
        for i in range(len(teams)):
            team_points = self.team_point_history[teams[i][0]][-1] if teams[i][0] in self.team_point_history else 0
            team_rankchange = self.team_rank_history[teams[i][0]][-1] - self.team_rank_history[teams[i][0]][-2] if len(self.team_rank_history[teams[i][0]]) > 1 else 0
            teams[i].append(team_points)
            if team_rankchange > 0 :
                teams[i].append(f"↓ {team_rankchange}")
            elif team_rankchange < 0:
                teams[i].append(f"↑ {-team_rankchange}")
            else:
                teams[i].append(" = ")
            for player_name, player in self.players[teams[i][0]].items():
                teams[i].append(player.name + f" ({player.life})" if player.is_alive() else player.name + " (X)")
        teams.sort(key=lambda x: x[1], reverse=True)
        for i in range(len(teams)):
            teams[i].insert(0, i+1)
        table_colnames = ["Rank", "Team", "Points", "Change", "Player1", "Player2", "Player3", "Player4"]
        table = ax.table(cellText=teams, colLabels=table_colnames, cellLoc='center', loc='center', colWidths = [0.05, 0.2, 0.1, 0.1, 0.15, 0.15, 0.15, 0.15])
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        for i in range(len(teams)):
            table[i+1, 0].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            table[i+1, 1].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            table[i+1, 2].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            team_rankchange = self.team_rank_history[teams[i][1]][-1] - self.team_rank_history[teams[i][1]][-2] if len(self.team_rank_history[teams[i][1]]) > 1 else 0
            table[i+1, 3].set_facecolor(plt.cm.RdYlGn(128 - 32* team_rankchange))  # Normalize rank change to a color scale
            for j in range(4, len(table_colnames)):
                _player_name = teams[i][j]
                if "(X)" in _player_name:
                    table[i+1, j].set_facecolor('lightcoral')
                elif "(2)" in _player_name:
                    table[i+1, j].set_facecolor('lightgreen')
                else:
                    table[i+1, j].set_facecolor('lightyellow')
        table.scale(1.2, 1.2)
        plt.title(f"MMCS4 HITW Team Scoreboard Game {self.game} - Round {self.round} - Special Round: {SpecialRound.NAMES[self.specialRound]}")
        plt.tight_layout()
        plt.show()

        #2. Print individual scoreboard
        fig, ax = plt.subplots(figsize=(8, 16)) 
        ax.axis("off")
        table_columns = ["Rank", "Team", "Player", "Change", "Total Points", "Lives"]
        for i in range(self.game):
            table_columns.append(f"G{i+1} Points")
            table_columns.append(f"G{i+1} Rank")
        _players = []
        for team, players in self.players.items():
            for player_name, player in players.items():
                _player = [None, player.team, player.name, self.player_rank_history[player.name][-1] - self.player_rank_history[player.name][-2] if len(self.player_rank_history[player.name]) > 1 else 0, sum(player.game_points), player.life]
                if _player[3] > 0:
                    _player[3] = f"↓ {_player[3]}"
                elif _player[3] < 0:
                    _player[3] = f"↑ {-_player[3]}"
                else:
                    _player[3] = " = "
                for i in range(self.game):
                    _player.append(player.game_points[i])
                    _player.append(player.game_rank[i])
                _players.append(_player)
        _players.sort(key=lambda x: (x[4]), reverse=True)
        for i in range(len(_players)):
            _players[i][0] = i + 1
        table = ax.table(cellText=_players, colLabels=table_columns, cellLoc='center', loc='center', colWidths = [0.05, 0.2, 0.15, 0.1, 0.1, 0.1] + [0.1]*self.game*2)
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        for i in range(len(_players)):
            table[i+1, 0].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            table[i+1, 1].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            table[i+1, 2].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            _playername = _players[i][2]
            _teamname = _players[i][1]
            _rankchange = self.player_rank_history[_playername][-1] - self.player_rank_history[_playername][-2] if len(self.player_rank_history[_playername]) > 1 else 0
            table[i+1, 3].set_facecolor(plt.cm.RdYlGn(128 - 8* _rankchange))  # Normalize rank change to a color scale
            table[i+1, 4].set_facecolor('white' if i % 2 == 0 else 'lightgray')
            table[i+1, 5].set_facecolor('lightgreen' if _players[i][5] == 2 else 'lightyellow' if _players[i][5] == 1 else 'lightcoral')
            for j in range(6, len(table_columns), 2):
                table[i+1, j].set_facecolor('white' if i % 2 == 0 else 'lightgray')
                table[i+1, j+1].set_facecolor(plt.cm.RdYlGn(256 - 4* _players[i][j+1]))
        table.scale(1, 1) 
        plt.title(f"MMCS4 HITW Individual Scoreboard - Game {self.game} - Round {self.round} - Special Round: {SpecialRound.NAMES[self.specialRound]}")
        plt.tight_layout()
        plt.show()
        #3. Print team rank history
        fig, ax = plt.subplots(figsize = (10, 6))
        for team, history in self.team_rank_history.items():
            ax.plot(history, label=team, marker='o')
        ax.set_title(f"MMCS4 HITW Team Rank History - Game {self.game} - Round {self.round} - Special Round: {SpecialRound.NAMES[self.specialRound]}")
        ax.set_xlabel("Round")
        ax.set_xticks(range(sum(self.game_rounds)))
        ax.set_ylabel("Rank")
        

        game1_rounds = self.game_rounds[0]
        game2_rounds = self.game_rounds[1] + game1_rounds

        if game2_rounds > game1_rounds:
            ax.axvline(x=game1_rounds, color='r', linestyle='--', label='Game 1 End')
        if self.game_rounds[2] > 0:
            ax.axvline(x=game2_rounds, color='g', linestyle='--', label='Game 2 End')
            #ax.fill_between(range(game1_rounds, game2_rounds+1), [0]*(game2_rounds-game1_rounds), color='lightgray', alpha=0.5, label='Game 2')
        ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()
        plt.show()
        return

    def generate_death_message(self, victim_name, team_name, wall_name, life_remaining, wall_name2=None):
        lst_possible_messages = []
        match self.specialRound:
            case SpecialRound.SWEEPER:
                lst_possible_messages = [
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "swept away", "by", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "didn't see", wall_name, "coming."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.ORANGE, Colors.RED]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "AFK", "while", wall_name, "crashed into them."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "reacted too slowly", "to", wall_name, "and got swept away."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "failed to dodge", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "pushed off the edge", "by", wall_name, "while taking a selfie."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "...", "Did they even try?", "(", wall_name, ")"],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    )
                ]
            case SpecialRound.CROSS:
                lst_possible_messages = [
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "crossed out", "by", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "teleported to King's Cross", "by", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "crossed off the list", "by", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "sliced", "by", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "found themselves in a crossfire", "with", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "shouldnt've crossed paths", "with", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "crossed the line", "of", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    )
                ]
            case SpecialRound.CRUSHER:
                lst_possible_messages = [
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "crushed", "by", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name+".7z", "from", team_name, "was", "squashed", "by", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name+".rar", "from", team_name, "was", "flattened", "by", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE,Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "thwomped", "by", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE,Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "under too much pressure", "from", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE,Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name+".zip", "from", team_name, "was", "compressed", "by", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE,Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "lost 1 dimension", "to", wall_name, "and", wall_name2, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    )
                ]
            case SpecialRound.SHRINK:
                if wall_name == "Void":
                    lst_possible_messages = [
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "fell into the void."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "thought the void was safe."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "didn't notice the blocks disappearing from underneath."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "lost their footing."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "jumped too far."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "Couldn't escape Newton's law of gravity."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "walked off the map."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED]
                        )
                    ]
                else:
                    lst_possible_messages = [
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "was", "too slow", "for", wall_name, "."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "...", "We'll blame it on the lag.", "(", wall_name, ")"],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "was", "too busy", "to notice", wall_name, "."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "was", "caught off guard", "by", wall_name, "."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "didn't find the Hole in the Wall", "of", wall_name, "."],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            ["<",victim_name, f"({team_name})",":", "How is it even possible to get through", wall_name, "?", ">"],
                            [Colors.RESET, Colors.YELLOW, Colors.YELLOW, Colors.RESET, Colors.PINK, Colors.ORANGE, Colors.PINK, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            [victim_name, "from", team_name, "forgot the rules of the game.", "(", wall_name, ")"],
                            [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            ["[SYSTEM]", "Removed", random.randint(3, 7), "messages", "from", victim_name, f"({team_name})", "Reason:", "Swearing", "(", wall_name, ")"],
                            [Colors.BLUE, Colors.BLUE, Colors.YELLOW, Colors.BLUE, Colors.BLUE, Colors.YELLOW, Colors.YELLOW, Colors.BLUE, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            ["Roses are red,", "violets are blue,", victim_name, f"({team_name})", "tried to dodge", wall_name, ",", "but they failed too."],
                            [Colors.RED, Colors.BLUE, Colors.YELLOW, Colors.YELLOW, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.RESET]
                        ),
                        ColorMsg.return_colored_texts(
                            [wall_name, "RE:MASTER Lv."+str(random.randint(14, 16)), "was too hard for", victim_name, "from", team_name, "."],
                            [Colors.ORANGE, Colors.RESET, Colors.RED, Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET]
                        )
                    ]
            case _:
                lst_possible_messages = [
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "too slow", "for", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "...", "We'll blame it on the lag.", "(", wall_name, ")"],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "too busy", "to notice", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "was", "caught off guard", "by", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "didn't find the Hole in the Wall", "of", wall_name, "."],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        ["<",victim_name, f"({team_name})",":", "How is it even possible to get through", wall_name, "?", ">"],
                        [Colors.RESET, Colors.YELLOW, Colors.YELLOW, Colors.RESET, Colors.PINK, Colors.ORANGE, Colors.PINK, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [victim_name, "from", team_name, "forgot the rules of the game.", "(", wall_name, ")"],
                        [Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        ["[SYSTEM]", "Removed", random.randint(3, 7), "messages", "from", victim_name, f"({team_name})", "Reason:", "Swearing", "(", wall_name, ")"],
                        [Colors.BLUE, Colors.BLUE, Colors.YELLOW, Colors.BLUE, Colors.BLUE, Colors.YELLOW, Colors.YELLOW, Colors.BLUE, Colors.RED, Colors.RESET, Colors.ORANGE, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        ["Roses are red,", "violets are blue,", victim_name, f"({team_name})", "tried to dodge", wall_name, ",", "but they failed too."],
                        [Colors.RED, Colors.BLUE, Colors.YELLOW, Colors.YELLOW, Colors.RESET, Colors.ORANGE, Colors.RESET, Colors.RESET]
                    ),
                    ColorMsg.return_colored_texts(
                        [wall_name, "RE:MASTER Lv."+str(random.randint(13, 15)), "was too hard for", victim_name, "from", team_name, "."],
                        [Colors.ORANGE, Colors.RESET, Colors.RED, Colors.YELLOW, Colors.RESET, Colors.YELLOW, Colors.RESET]
                    )
                ]
        length = len(lst_possible_messages)
        if length == 0:
            raise ValueError("No possible death messages found for the special round.")
        random_index = random.randint(0, length-1)
        _msg = lst_possible_messages[random_index]
        return ColorMsg.return_colored_texts([_msg, f"({life_remaining} ❤ )"], [Colors.RESET, Colors.GREEN if life_remaining > 0 else Colors.RED])
    def print_all_possible_death_messages(self): #Only for DEBUG
        for special_round in [SpecialRound.SWEEPER, SpecialRound.CROSS, SpecialRound.CRUSHER, SpecialRound.SHRINK]:
            print(f"Possible death messages for {SpecialRound.NAMES[special_round]}:")
            self.specialRound = special_round
            lst_messages = self.generate_death_message("Player", "Team", "Void")
            for message in lst_messages:
                print(message)
            print("\n")

    def battle(self):
        names = self.generate_names()
        lst_params = [str(self.game), str(self.round)]
        self.dataMessenger.send_data(names, lst_params = lst_params)
        return self.dataMessenger.read_result(lst_params = lst_params)
    def check_game_end(self):
        if self.round > GameConfig.MAX_ROUND.value:
            print(f"Game {self.game} ended after {self.round-1} rounds.")
            return True
        surviving_players = self.get_surviving_players()
        if(len(surviving_players) <=1):
            print(f"Game {self.game} ended with {len(surviving_players)} players remaining.")
            return True
        else:
            surviving_teams = set()
            for player in surviving_players:
                team = self.namedataReader.get_team(player)
                if team is None:
                    raise ValueError(f"Player {player} does not belong to any team. Check Namedata.xlsx or if you are using saves from another game.")
                surviving_teams.add(team)
            if len(surviving_teams) <= 1:
                print(f"Game {self.game} ended with {len(surviving_teams)} teams remaining.")
                return True
        return False
    def end_tournament(self):
        self.save_game_state()
        print(f"Game state saved for {self.gameName}.")
        self.driver.quit()
        print(f"Driver closed for {self.gameName}.")
    def reconstruct_team_point_history(self):
        self.team_point_history = {}
        for team in self.players.keys():
            self.team_point_history[team] = []
        for i in range(GameConfig.GAME.value):
            _round = self.game_rounds[i]
            if _round == 0:
                continue
            for j in range(_round):
                for team, players in self.players.items():
                    total_points = sum(player.point_history[sum(self.game_rounds[:i]) + j  if i>0 else j ] for player in players.values())
                    self.team_point_history[team].append(total_points)
        for team, players in self.players.items():
            total_points = sum(sum(player.game_points) for player in players.values())
            self.team_point_history[team].append(total_points)
        if GameConfig.DEBUG.value:
            for team, points in self.team_point_history.items():
                print(f"DEBUG: {team} has points history: {points}")
    def construct_player_rank_history(self):
        self.player_rank_history = {}
        _initial_rank = 1
        for team, players in self.players.items():
            for player_name, player in players.items():
                self.player_rank_history[player_name] = [_initial_rank]
                _initial_rank += 1
        for i in range(GameConfig.GAME.value):
            _round = self.game_rounds[i] 
            if _round == 0:
                continue
            for j in range(_round):
                all_players = []
                for team, players in self.players.items():
                    for player_name, player in players.items():
                        all_players.append((player.name, player.point_history[sum(self.game_rounds[:i]) + j  if i>0 else j ]))
                all_players.sort(key=lambda x: x[1], reverse=True)
                for _player in all_players:
                    player_name = _player[0]
                    player_point = _player[1]
                    rank = all_players.index(_player) + 1
                    self.player_rank_history[player_name].append(rank)
        
        if GameConfig.DEBUG.value:
            for player_name, ranks in self.player_rank_history.items():
                print(f"DEBUG: {player_name} has rank history: {ranks}")
    def construct_team_rank_history(self):
        self.team_rank_history = {}
        _initial_rank = 1
        for team in self.players.keys():
            self.team_rank_history[team] = [_initial_rank]
            _initial_rank += 1
        for i in range(GameConfig.GAME.value):
            _round = self.game_rounds[i]
            if _round == 0:
                continue
            for j in range(_round):
                all_teams = []
                for team, players in self.players.items():
                    total_points = sum(player.point_history[sum(self.game_rounds[:i]) + j if i>0 else j ] for player in players.values())
                    all_teams.append((team, total_points))
                all_teams.sort(key=lambda x: x[1], reverse=True)
                for _team in all_teams:
                    team_name = _team[0]
                    team_point = _team[1]
                    rank = all_teams.index(_team) + 1
                    self.team_rank_history[team_name].append(rank)
        for team, players in self.players.items():
            all_teams = []
            total_points = sum(sum(player.game_points) for player in players.values())
            all_teams.append((team, total_points))
            all_teams.sort(key=lambda x: x[1], reverse=True)
            for _team in all_teams:
                team_name = _team[0]
                team_point = _team[1]
                rank = all_teams.index(_team) + 1
                self.team_rank_history[team_name].append(rank)
        if GameConfig.DEBUG.value:
            for team, ranks in self.team_rank_history.items():
                print(f"DEBUG: {team} has rank history: {ranks}")

class Player:
    def __init__(self, name, team):
        #Overall stats
        self.name = name
        self.team = team
        self.game_points = [0 for _ in range(GameConfig.GAME.value)]
        self.game_rank = [0 for _ in range(GameConfig.GAME.value)]
        self.survived_rounds = [0 for _ in range(GameConfig.GAME.value)]
        self.point_history = []
        #Round stats
        self.life = GameConfig.MAX_LIFE.value
        self.rank = 0
        self.point = 0
        self.survived_round = 0
        self.roundscore = 0
        self.alive = 1

    def is_alive(self):
        return self.alive == 1
    def reset_round(self):
        self.life = GameConfig.MAX_LIFE.value
        self.rank = 0
        self.point = 0
        self.survived_round = 0
        self.roundscore = 0
        self.alive = 1
    def wait_for_yes(self):
        self.dataMessenger.wait_for_yes()
    def update_stat(self, game):
        self.game_points[game-1] = self.point
        self.game_rank[game-1] = self.rank
        self.survived_rounds[game-1] = self.survived_round
        self.point_history.append(self.point + sum(self.game_points[:game-1]) if game > 1 else self.point)
        if self.life<= 0:
            self.alive = 0

class Wall:
    def __init__(self, index):
        self.index = index
        self.direction = WallDirection.RIGHT
        self.roundscore = 6
    def set_direction(self, direction):
        if direction in [WallDirection.UP, WallDirection.DOWN, WallDirection.LEFT, WallDirection.RIGHT, WallDirection.ALL, WallDirection.NONE]:
            self.direction = direction
        else:
            raise ValueError("Invalid wall direction.")
    def map_direction(self):
        dict_direction = {
            0: WallDirection.UP,
            1: WallDirection.UP,
            2: WallDirection.DOWN,
            3: WallDirection.DOWN,
            4: WallDirection.LEFT,
            5: WallDirection.LEFT,
            6: WallDirection.RIGHT,
            7: WallDirection.RIGHT,
            8: WallDirection.RIGHT,
            9: WallDirection.RIGHT,
        }
        return dict_direction[self.roundscore%10]
    @staticmethod
    def getWallindex(playername):
        if playername is np.nan:
            return None
        if "_" not in playername:
            return None
        if playername in ["_demon", "_zombie", "_phantom"]:
            return None
        index = playername.strip("↑↓←→").split("_")[1]
        return int(index)-1 if index.isdigit() else None
    def do_damage(self, data2, colName, index):
        match self.direction:
            case WallDirection.UP:
                return self.do_UP_damage(data2, colName, index)
            case WallDirection.DOWN:
                return self.do_DOWN_damage(data2, colName, index)
            case WallDirection.LEFT:
                return self.do_LEFT_damage(data2, colName, index)
            case WallDirection.RIGHT:
                return self.do_RIGHT_damage(data2, colName, index)
            case WallDirection.ALL:
                all_damages = []
                all_damages.append(self.do_UP_damage(data2, colName, index))
                all_damages.append(self.do_DOWN_damage(data2, colName, index))
                all_damages.append(self.do_LEFT_damage(data2, colName, index))
                all_damages.append(self.do_RIGHT_damage(data2, colName, index))
                return [damage for damage in all_damages if damage is not None]
            case WallDirection.NONE:
                return None
    def do_UP_damage(self, data2, colName, index):
        if index == 0:
            return None
        pos = data2[colName].iloc[index-1]
        return [pos, self.index]
    def do_DOWN_damage(self, data2, colName, index):
        if index == len(data2) - 1:
            return None
        pos = data2[colName].iloc[index+1]
        return [pos, self.index]
    def do_LEFT_damage(self, data2, colName, index):
        if colName == "Name":
            return None
        pos = data2["Name"].iloc[index]
        return [pos, self.index]
    def do_RIGHT_damage(self, data2, colName, index):
        if colName == "Killer":
            return None
        pos = data2["Killer"].iloc[index]
        return [pos, self.index]

                
if __name__ == "__main__":
    if GameConfig.DEBUG.value:
        print("Debug mode is ON. Running HITW_NEW in debug mode.")
    HITW = HITW_NEW()
    print("HITW_NEW initialized successfully.")
    while(HITW.game <= GameConfig.GAME.value):
        print(f"Starting game {HITW.game}...")
        HITW.Game()
        HITW.game += 1
        if HITW.game <= GameConfig.GAME.value:
            HITW.round = 1
            HITW.specialRound = SpecialRound.NONE
            HITW.wallcount = HITW.round + 2
            HITW.walls = [Wall(i) for i in range(HITW.wallcount)]
            print(f"Game {HITW.game} ended. Starting next game...")
            HITW.gameState = None # Reset game state for the next game
            for team, players in HITW.players.items():
                for player_name, player in players.items():
                    player.reset_round()
    HITW.end_tournament()
    print("Tournament ended successfully.")

