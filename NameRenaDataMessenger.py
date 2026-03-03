
import os
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import pandas as pd
from NameRenaDataProcessor import NameRenaDataProcessor
from NameRenaBattleGenerator import NameRenaBattleGenerator
import time
DEBUG = False
class NameRenaDataMessenger:
    def __init__(self, driver, gameName, InFileName="round.txt", OutFileName="result.xlsx", seed_prefix="MMCS4", seed_range=1e9, seed_generation="Random"):
        self.Reader = NameRenaDataProcessor(gameName, OutFileName)
        self.OutFileName = self.Reader.filename
        self.gameName = gameName
        self.BattleGenerator = NameRenaBattleGenerator(gameName, InFileName, seed_prefix=seed_prefix, seed_range=seed_range, seed_generation=seed_generation)
        self.InFileName = self.BattleGenerator.filename
        self.flag_existingFile = False
        self.driver = driver
        self.driver.get("https://namerena.github.io")
        if self.driver.current_url != "https://namerena.github.io/":
            raise Exception("Failed to load NameRena website. Please check your internet connection or the URL.")
        self.driver.implicitly_wait(10)
        print(f"Initialized NameRenaDataMessenger with {InFileName} and {OutFileName}")
        google_ads = self.driver.find_elements(By.TAG_NAME, "ins")
        for ad in google_ads:
            self.driver.execute_script("arguments[0].remove();", ad)
            time.sleep(0.1)  # Give some time for the ad to be removed
        print("Removed Google ads from the page.")

    def set_IN_filename(self, filename):
        self.BattleGenerator.change_filename(filename)
        self.InFileName = self.BattleGenerator.filename
        print(f"Input filename set to {self.InFileName}")
    def set_OUT_filename(self, filename):
        self.Reader.change_filename(filename)
        self.OutFileName = self.Reader.filename
        print(f"Output filename set to {self.OutFileName}")
    def send_data(self, data, lst_params=None):
        if not isinstance(data, dict):
            raise ValueError("Data must be a dictionary with keys as column names and values as lists.")
        if not data:
            raise ValueError("Data dictionary is empty. Nothing to send.")
        lst_params_prefix = "_".join(lst_params) + "_" if lst_params else ""
        result_dirname = os.path.join(sys.path[0], "saves", self.gameName, "result")
        if not os.path.exists(result_dirname):
            os.makedirs(result_dirname)
        result_files = [f for f in os.listdir(result_dirname) if f.startswith(lst_params_prefix)]
        if result_files and lst_params is not None:
            latest_file = max(result_files, key=lambda x: os.path.getctime(os.path.join(result_dirname, x)))
            print("Existing file found:", latest_file)
            print("The existence of this file likely suggests that the game was interrupted.")
            print("If you are starting a new game, consider deleting the existing file.")
            print("Use this file? (y/n)")
            while True:
                _input = input().strip().lower()
                if _input == 'y':
                    self.set_OUT_filename(latest_file)
                    print(f"Using existing file: {self.OutFileName}")
                    self.flag_existingFile = True
                    return
                elif _input == 'n':
                    print("Continuing with a new file.")
                    break
                else:
                    print("Invalid input. Please enter 'y' or 'n'.")
        self.check_driver_integrity()
        content= self.BattleGenerator.generate_battle(dict_names=data, lst_params=lst_params)
        self.textarea = self.driver.find_element(By.TAG_NAME, "textarea")
        self.goBtn = self.driver.find_element(By.CLASS_NAME, "goBtn")
        if self.textarea is None or self.textarea.is_displayed() == False:
            while True:
                try:
                    self.refreshBtn = self.driver.find_element(By.ID, "refreshBtn")
                    self.refreshBtn.click()
                    self.textarea = self.driver.find_element(By.TAG_NAME, "textarea")
                    self.goBtn = self.driver.find_element(By.CLASS_NAME, "goBtn")
                    if self.textarea.is_displayed():
                        break
                except Exception as e:
                    print("Waiting for textarea and go button to appear...")
                    time.sleep(0.5)
        self.textarea.clear()
        self.textarea.send_keys(content)
        print(f"Data sent from {self.InFileName}")
        self.goBtn.click()
        time.sleep(1)
        self.fastBtn = None
        #self.driver.maximize_window()
        while self.fastBtn is None:
            try:
                self.fastBtn = self.driver.find_element(By.ID, "fastBtn")
            except Exception as e:
                print("Waiting for fast button to appear...")
                time.sleep(0.1)
        while True:
            try:
                self.fastBtn.click()
                print("Fast button clicked.")
                break
            except Exception as e:
                print("Fast button not clickable yet, retrying...")
                time.sleep(0.1)
        print("Fast button clicked.")
        if not DEBUG:
            self.wait_for_yes() #Wait for user to screenshot the result
        self.BattleGenerator.copy_battle_file(lst_params)
        print(f"Battle file copied to {self.BattleGenerator.copyfilename}")
        self.refreshBtn = self.driver.find_element(By.ID, "refreshBtn")
        self.refreshBtn.click()
    def wait_for_yes(self):
        print("Press 'y' to continue.")
        while True:
            user_input = input()
            if user_input.lower() == 'y':
                break
    def read_result(self, lst_params=None):
        if self.flag_existingFile:
            self.Reader.read_data(lst_params=lst_params)
            self.flag_existingFile = False
            print(f"Data read from existing file: {self.OutFileName}")
            return self.Reader.data1, self.Reader.data2
        mdframe = self.driver.find_element(By.CLASS_NAME, "mdframe")
        self.driver.switch_to.frame(mdframe)
        pagebody = self.driver.find_element(By.CLASS_NAME, "main")
        _rows = pagebody.find_elements(By.CLASS_NAME, "row")[1:] #DATA1
        table = pagebody.find_element(By.TAG_NAME, "table") #DATA2
        data1 = []
        for i in range(len(_rows)):
            _text = _rows[i].text.split("\n")
            full_text = " ".join(_txt.strip() for _txt in _text if _txt.strip())
            #print(f"Row {i}: {full_text}")
            if full_text.startswith("seed:"):
                continue
            data1.append(full_text)
        data2 = []
        for row in table.find_elements(By.TAG_NAME, "tr"):
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) > 0:
                data2.append([col.text for col in cols])
        df_data1= pd.DataFrame(data1, columns=["Data1"])
        if data1==[] or data2==[]:
            raise ValueError("No data found in the result page.")
        #First row is header
        df_data2 = pd.DataFrame(data2[1:], columns=data2[0])
        df_data1.to_excel(self.OutFileName, index=False, sheet_name="Data1")
        excel_writer = pd.ExcelWriter(self.OutFileName, mode='a')
        df_data2.to_excel(excel_writer, index=False, sheet_name="Data2")
        excel_writer.close()
        print(f"Result read and saved to {self.OutFileName}")
        #if debug: open the file
        if DEBUG:
            os.startfile(self.OutFileName)
        self.driver.switch_to.default_content()
        self.Reader.read_data(lst_params = lst_params)
        return self.Reader.data1, self.Reader.data2
    def check_driver_integrity(self):
        if self.driver is None or not self.driver.current_url.startswith("https://namerena.github.io"):
            print("Driver is not initialized or not on the correct page. Reinitializing...")
            self.driver = webdriver.Edge()
            self.driver.get("https://namerena.github.io")
            if self.driver.current_url != "https://namerena.github.io/":
                raise Exception("Failed to load NameRena website. Please check your internet connection or the URL.")
            self.driver.implicitly_wait(10)
            print("Driver reinitialized successfully.")
        else :
            print("Driver is already initialized and on the correct page.")
        

if __name__ == "__main__":
    driver = webdriver.Edge()   
    messenger = NameRenaDataMessenger(driver, "HITW")
    sample_data = {
        "PlayerName": ["Alice", "Bob", "Charlie"],
        "MiddleName": ["A.", "B.", "C."],
        "TeamName": ["Red", "Blue", "Green"],
        "Suffix": ["Jr.", "Sr.", "III"],
        "NRTeamNumber": ["PL01", "PL01", "NP01"]
    }
    messenger.send_data(sample_data)
    messenger.read_result()
    messenger.wait_for_yes()
    