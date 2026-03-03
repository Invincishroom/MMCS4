import pandas as pd
import os
import sys
class NameDataReader:
    filename = ""
    data = {}
    teams = []
    players = []
    team_count = 0
    player_count = 0
    def __init__(self,filename):
        self.filename = os.path.join(sys.path[0],filename)
        exceldata = pd.read_excel(self.filename)
        listdata = exceldata.values.tolist()
        for i in range(len(listdata)):
            self.data[listdata[i][0].strip()] = [x.strip() for x in listdata[i][1:]]
            self.teams=list(self.data.keys())
            self.players=[]
            for team in self.teams:
                self.players+=self.data[team]
        self.team_count = len(self.teams)
        self.player_count = len(self.players)
        print(f"NameDataReader initialized with {self.team_count} teams and {self.player_count} players.")
    def get_team(self, player_name):
        for team, players in self.data.items():
            if player_name in players:
                return team
        return None
    def get_players(self, team_name):
        if team_name in self.data:
            return self.data[team_name]
        else:
            return []
    def iter_players(self):
        for team, players in self.data.items():
            for player in players:
                yield team, player
if(__name__=="__main__"):
    ndr = NameDataReader("Namedata.xlsx")
    print(ndr.data)