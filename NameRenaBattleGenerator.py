import os
import sys
import pandas as pd
from datetime import datetime
from random import randint
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
class NameRenaBattleGenerator:
    def __init__(self, gameName, filename, seed_prefix="MMCS4", seed_range=1e9, seed_generation="Random"):
        self.gameName = gameName
        self.filename = os.path.join(sys.path[0], "saves", gameName, "battle", filename)
        self.seedlogfileName = os.path.join(sys.path[0], "saves", gameName, "battle", "seedlog.xlsx")
        self.seed_prefix = seed_prefix
        self.seed_range = seed_range
        self.seed_generation = seed_generation
        if self.seed_generation == "Sequential":
            self.sequential_counter = 0
        #df_names format:
        #columns = PlayerName, MiddleName, TeamName, Suffix, NRTeamNumber
        #NRTeamNumber is a 4-character string. [0:2] is "PL" or "NP" (Player or Non-Player), [2:4] is the team number.
    def generate_battle(self, dict_names=None, lst_params=None):
        self.df_names = pd.DataFrame(dict_names)
        if self.df_names.empty:
            raise ValueError("No data provided to generate battle.")
        if not os.path.exists(os.path.dirname(self.filename)):
            os.makedirs(os.path.dirname(self.filename))
        if not os.path.exists(self.filename):
            with open(self.filename, "w", encoding="utf-8") as f:
                f.write("")
        with open(self.filename, "w", encoding="utf-8") as f:
            for index, row in self.df_names.iterrows():
                f.write(f"{row['PlayerName']}")
                if pd.notna(row["MiddleName"]) and str(row["MiddleName"]).strip() != "":
                    f.write(" - ")
                    f.write(f"{row['MiddleName']}")
                if pd.notna(row["TeamName"]) and str(row["TeamName"]).strip() != "":
                    f.write("@")
                    f.write(f"{row['TeamName']}")
                if pd.notna(row["Suffix"]) and str(row["Suffix"]).strip() != "":
                    f.write("+")
                    f.write(f"{row['Suffix']}")
                if index < len(self.df_names) - 1:
                    next_row_NRTeamNumber = self.df_names.iloc[index + 1]['NRTeamNumber']
                    if row['NRTeamNumber']!= next_row_NRTeamNumber:
                        f.write("\n")
                    f.write("\n")
                else:
                    f.write("\n")
                    f.write("\n")
            if self.seed_generation == "Random":
                timestamp, random_seed=self.generate_random_seed()
            elif self.seed_generation == "Sequential":
                timestamp, random_seed = self.generate_sequential_seed()
            elif self.seed_generation == "Manual":
                print("Enter a custom seed: (starting and trailing spaces will be stripped)")
                random_seed = input().strip()
                timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
            f.write(f"{random_seed}\n")
            print(f"Battle data written to {self.filename}")
            f.close()
            self.timestamp = timestamp
            self.random_seed = random_seed
        with open(self.filename, "r", encoding="utf-8") as f:
            content = f.read()
        return content
    def copy_battle_file(self, lst_params=None):
        self.copyfilename = f"{self.timestamp}.txt"
        if lst_params is not None:
            self.copyfilename = "_".join(lst_params) + "_" + self.copyfilename
        self.copyfilename = os.path.join(sys.path[0], "saves", self.gameName, "battle", self.copyfilename)
        print(f"Copying battle file to {self.copyfilename}")
        if not os.path.exists(os.path.dirname(self.copyfilename)):
            os.makedirs(os.path.dirname(self.copyfilename))
        with open(self.copyfilename, "w", encoding="utf-8") as f:
            with open(self.filename, "r", encoding="utf-8") as original_file:
                content = original_file.read()
                f.write(content)

    def generate_random_seed(self):
        seed = f"seed: {self.seed_prefix}_{randint(0, int(self.seed_range))}@!" 
        timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        self.copyfilename= os.path.join(sys.path[0], "saves", self.gameName, "battle", f"{timestamp}.txt")
        return timestamp, seed
    def generate_sequential_seed(self):
        seed = f"seed: {self.seed_prefix}_{str(self.sequential_counter)}@!"
        timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        self.sequential_counter += 1
        self.copyfilename= os.path.join(sys.path[0], "saves", self.gameName, "battle", f"{timestamp}.txt")
        return timestamp, seed
    def save_seed_log(self):
        if not os.path.exists(self.seedlogfileName):
            df = pd.DataFrame(columns=["Timestamp", "Seed"])
        else:
            df = pd.read_excel(self.seedlogfileName)
        new_row = {"Timestamp": self.timestamp, "Seed": self.random_seed}
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_excel(self.seedlogfileName, index=False)
        print(f"Seed log saved to {self.seedlogfileName}")
    
    def change_filename(self, new_filename):
        self.filename = os.path.join(sys.path[0], "saves", self.gameName, "battle", new_filename)
        print(f"Filename changed to {self.filename}")

if __name__ == "__main__":
    driver = webdriver.Edge()
    driver.get("https://namerena.github.io")
    sample_data = {
        "PlayerName": ["Alice", "Bob", "Charlie"],
        "MiddleName": ["A.", "B.", "C."],
        "TeamName": ["Red", "Blue", "Green"],
        "Suffix": ["Jr.", None, "III"],
        "NRTeamNumber": ["PL01", "PL01", "NP01"]
    }
    generator = NameRenaBattleGenerator("HITW","round.txt")
    content = generator.generate_battle(sample_data, lst_params=["MMCS4", "test"])
    textarea = driver.find_element(By.TAG_NAME, "textarea")
    textarea.send_keys(content)

    button = driver.find_element(By.CLASS_NAME, "goBtn")
    button.click()
    # Uncomment the following line to wait for 5 seconds before closing the browser
    time.sleep(4)
    button2= driver.find_element(By.ID, "fastBtn")
    button2.click()
    time.sleep(15)
    #driver.quit()
