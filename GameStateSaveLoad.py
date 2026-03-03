import os
import sys
import pandas as pd
from datetime import datetime
# GameStateSaver and GameStateLoader classes for saving and loading game state
# These classes handle saving and loading game state to/from Excel files
class GameStateSaver:
    def __init__(self, gameName):
        self.gameName = gameName
        self.dirname = os.path.join(sys.path[0], "saves", gameName, "gamestate")
        if not os.path.exists(self.dirname):
            os.makedirs(self.dirname)
        print(f"GameStateSaver initialized for {gameName} with directory {self.dirname}")

    def save_state(self, data, lst_params=None):
        #Data format: dict {"sheet_name": DataFrame}
        if not isinstance(data, dict):
            raise ValueError("Data must be a dictionary with sheet names as keys and DataFrames as values.")
        if not data:
            raise ValueError("Data dictionary is empty. Nothing to save.")
        # Save each DataFrame to the specified sheet in the Excel file
        timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        if lst_params is not None:
            timestamp = "_".join(lst_params) + "_" + timestamp
        self.filename = os.path.join(self.dirname, f"{timestamp}.xlsx")
        if not os.path.exists(os.path.dirname(self.filename)):
            os.makedirs(os.path.dirname(self.filename))
        print(f"Saving game state to {self.filename}")
        with pd.ExcelWriter(self.filename) as writer:
            for sheet_name, df in data.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                print(f"Saved {sheet_name} to {self.filename}")

class GameStateLoader:
    def __init__(self, gameName):
        self.gameName = gameName
        self.save_dir = os.path.join(sys.path[0], "saves", gameName, "gamestate")
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
        print(f"GameStateLoader initialized for {gameName} with directory {self.save_dir}")
    def load_state(self):
        files = [f for f in os.listdir(self.save_dir) if f.endswith('.xlsx')]
        if not files:
            print(f"No save files found for {self.gameName}")
            return None
        files.sort(key=lambda x: os.path.getctime(os.path.join(self.save_dir, x)), reverse=True)
        # Load the latest file by default
        latest_file = files[0]
        # Wait for user to confirm load from latest version
        print("Available save files:")
        for i in range(len(files)):
            print(f"{i+1}: {files[i]}")
        while(True):
            user_input = input("Press 'y' to load the latest save file, or the number of file to load, or 'q' to initialize a new game: ")
            if user_input.lower() == 'y':
                break
            elif user_input.isdigit() and 1 <= int(user_input) <= len(files):
                latest_file = files[int(user_input) - 1]
                break
            elif user_input.lower() == 'q':
                print("Initializing a new game.")
                return None 
            else:
                print("Invalid input. Please try again.")
        file_path = os.path.join(self.save_dir, latest_file)
        print(f"Loading state from {file_path}")
        return pd.read_excel(file_path, sheet_name=None)

if __name__ == "__main__":
    game_name = "MyGame"
    saver = GameStateSaver(game_name)
    loader = GameStateLoader(game_name)
    # Example usage
    data_to_save = {
        "PlayerData": pd.DataFrame({"Name": ["Alice", "Bob"], "Score": [100, 200]}),
        "GameSettings": pd.DataFrame({"Setting": ["Difficulty", "Volume"], "Value": ["Hard", 75]})
    }
    saver.save_state(data_to_save)
    loaded_data = loader.load_state()
    print("Loaded data:")
    print(loaded_data)