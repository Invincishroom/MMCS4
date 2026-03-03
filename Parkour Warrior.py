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

class GameConfig(Enum):
    MAX_ROUND = 32
    DEBUG = False
    STAGE_LENGTH = 800
    STAGE_NUMS = 8
    STAGE_LEVELS = 4 # Number of levels in each stage

StageConfigs = [{},{ #Index matches stage number
        "BlockCount": 20, #Stage 1
        "Rwd": 500,
        "Penalty": 100,
        "StageName": "Jump"
    },
    {
        "MinLadder": 3, #Stage 2
        "Rwd": 400,
        "Penalty": 200,
        "StageName": "Ladder"
    },
    {
        "GapMult": 0.5, #Stage 3
        "Rwd": 750,
        "Penalty": 100,
        "StageName": "Leap"
    },
    {
        "BeamCount": 2, #Stage 4
        "Rwd": 600,
        "Penalty": 300,
        "StageName": "Balance Beams"
    },
    {
        "PlatformPairMult": 0.25, #Stage 5
        "Rwd": 800,
        "Penalty": 9999999,
        "StageName": "Floating Platforms"
    },
    {
        "MinScoreThres": 0.75, #Stage 6
        "MaxScoreThres": 1.5,
        "MinKillThres": -1,
        "MaxKillThres": 0,
        "BaseRwd": 1200,
        "ContinuousMult": 0.8,
        "StageName": "Slime Jump"
    },
    {
        "Rwd": 1000, #Stage 7
        "Penalty": 500, #Unused
        "StageName": "Head-Hitters"
    },
    {
        "PillarCount": 5, #Stage 8
        "TargetCount": 1,
        "Rwd": 1600,
        "Penalty": 500, #Unused
        "StageName": "Neos"
    }
    ]

class ParkourWarrior:
    def __init__(self, gameName="Parkour Warrior", InFileName="round.txt", OutFileName="result.xlsx"):
        self.gameName = gameName
        self.driver = webdriver.Chrome()
        self.dataMessenger = NameRenaDataMessenger(self.driver, gameName, InFileName, OutFileName)
        self.namedataReader = NameDataReader(self.gameName)
        self.gameStateSaver = GameStateSaver(self.gameName)
        self.gameStateLoader = GameStateLoader(self.gameName)
        self.stage_configs = StageConfigs
        self.round = 1
        self.currentStage = 1 #Each stage is run separately
        self.load_configs()
        self.players = {}
        for team, players in self.namedataReader.iter_players():
            if team not in self.players:
                self.players[team] = {}
            self.players[team][players] = Player(players, team)
        self.teams = list(self.players.keys())
        self.team_count = self.namedataReader.team_count
        self.player_count = self.namedataReader.player_count

    def load_configs(self):
        config_filename = os.path.join(sys.path[0], "configs", f"{self.gameName}.xlsx")
        if not os.path.exists(config_filename):
            raise FileNotFoundError(f"Configuration file {config_filename} does not exist.")
        self.levelMultConfigs = pd.read_excel(config_filename, sheet_name="LevelMult")
        self.levelMultConfigs = self.levelMultConfigs.set_index("Stage")
        self.levelScoreConfigs = pd.read_excel(config_filename, sheet_name="LevelScore")
        self.levelScoreConfigs = self.levelScoreConfigs.set_index("Stage")
        print(f"Loaded configuration for {self.gameName} from {config_filename}")
        print(self.levelMultConfigs)
        print(self.levelScoreConfigs)
    
    def Game(self):
        while self.round <= GameConfig.MAX_ROUND.value:
            print(f"Round {self.round} starting...")
            while self.currentStage <= GameConfig.STAGE_NUMS.value:
                lst_players_in_stage = self.get_players_in_stage()
                if not lst_players_in_stage:
                    print(f"No players in stage {self.currentStage}.")
                    self.currentStage += 1
                    continue
                print(f"Stage {self.currentStage} starting with {len(lst_players_in_stage)} players.")
                names_df = self.generate_names(lst_players_in_stage)
                self.dataMessenger.send_data(names_df, lst_params=[str(self.round), str(self.currentStage)])
                _ , battle_results = self.dataMessenger.read_result(lst_params=[str(self.round), str(self.currentStage)])
                
                self.currentStage += 1
            self.round += 1

    def get_players_in_stage(self):
        lst_players_in_stage = []
        for team, players in self.players.items():
            for player_name, player in players.items():
                if player.currentStage == self.currentStage:
                    lst_players_in_stage.append(player)
        return lst_players_in_stage
    
    def generate_names(self, players_in_stage):
        results = {"PlayerName":[], "MiddleName": [], "TeamName": [], "Suffix": [], "NRTeamNumber": []}

        #player names
        player_index = 0
        for player in players_in_stage:
            results["PlayerName"].append(player.name)
            results["MiddleName"].append(player.team)
            results["TeamName"].append(player.team)
            results["Suffix"].append(None)
            results["NRTeamNumber"].append("PL"+str(player_index+1).zfill(2))
            player_index += 1
        #npcs
        stage_configs = StageConfigs[self.currentStage]
        stage_player_count = len(players_in_stage)
        if stage_player_count == 0:
            raise ValueError("No players in stage to generate names for.")
        match self.currentStage:
            case 1:
                for i in range(stage_configs["BlockCount"]):
                    results["PlayerName"].append(f"Block_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append(f"Block")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
            case 2:
                npc_count = max(stage_configs["MinLadder"], stage_player_count)
                for i in range(npc_count):
                    results["PlayerName"].append(f"Ladder_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append(f"Ladder")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
            case 3:
                block_count = stage_player_count
                gap_count = int(stage_player_count * stage_configs["GapMult"] + 1)
                for i in range(block_count):
                    results["PlayerName"].append(f"Block_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append(f"Block")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
                for i in range(gap_count):
                    results["PlayerName"].append(f"Gap_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append(f"Gap")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1+block_count).zfill(2))
            case 4:
                npc_count = stage_configs["BeamCount"]
                for i in range(npc_count):
                    results["PlayerName"].append(f"BalanceBeam_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append(f"BalanceBeam")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
            case 5:
                npc_count = int(stage_player_count * stage_configs["PlatformPairMult"]+1) * 2 #Each pair has 2 platforms
                for i in range(npc_count):
                    results["PlayerName"].append(f"Platform_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append(f"Platform")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
            case 6:
                results["PlayerName"].append("Slime")
                results["MiddleName"].append("PKW")
                results["TeamName"].append("Slime")
                results["Suffix"].append(None)
                results["NRTeamNumber"].append("NP01")
            case 7:
                ceiling_count = stage_player_count + 1
                floor_count = stage_player_count
                for i in range(ceiling_count):
                    results["PlayerName"].append(f"Ceiling_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append("Ceiling")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
                for i in range(floor_count):
                    results["PlayerName"].append(f"Floor_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append("Floor")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1+ceiling_count).zfill(2))
            case 8:
                pillar_count = stage_configs["PillarCount"]
                target_count = stage_configs["TargetCount"]
                for i in range(pillar_count):
                    results["PlayerName"].append(f"Pillar_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append("Pillar")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1).zfill(2))
                for i in range(target_count):
                    results["PlayerName"].append(f"Target_{i+1}")
                    results["MiddleName"].append("PKW")
                    results["TeamName"].append("Target")
                    results["Suffix"].append(None)
                    results["NRTeamNumber"].append("NP"+str(i+1+pillar_count).zfill(2))
        return results

class Player:
    def __init__(self, name, team):
        self.name = name
        self.team = team
        self.score = 0
        self.progress = 0
        self.roundscore = 0
        self.currentStage = 1
        self.currentLevel = 1
    def increment_level(self):
        if self.currentLevel < GameConfig.STAGE_LEVELS.value:
            self.currentLevel += 1
        else:
            self.currentLevel = 1
            self.currentStage += 1
    def update_progress(self):
        lst_passed_stages = []
        while self.progress >= GameConfig.STAGE_LENGTH.value:
            lst_passed_stages.append([self.currentStage, self.currentLevel, self.progress, self.name, self.team])
            self.progress -= GameConfig.STAGE_LENGTH.value
            self.increment_level()
        return lst_passed_stages
if __name__ == "__main__":
    game = ParkourWarrior()
    game.Game()
    print("Game completed.")
    # Save the game state
    game.gameStateSaver.save_game_state(game)
    print("Game state saved.")
