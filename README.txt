================================================================================
KOTH TOURNAMENT MANAGEMENT SYSTEM
================================================================================

OVERVIEW
--------
This is a King of the Hill (KOTH) tournament management system that orchestrates
competitive team-based games with detailed stat tracking and match progression.
The system supports elimination tournament formats with automatic state recovery,
MVP calculation, and comprehensive ranking generation.


PACKAGE REQUIREMENTS
--------------------

Core Dependencies:
  - Python 3.7+
  - selenium          (Web automation for game communication)
  - pandas            (Data handling and Excel I/O)
  - numpy             (Numerical computations)
  - matplotlib        (Data visualization)
  - prettytable       (Formatted table output)
  - openpyxl          (Excel reading engine)

WebDriver:
  By default, the system uses Microsoft Edge WebDriver. You can modify this:
  - For Edge: Ensure Microsoft Edge is installed and edgedriver.exe is in PATH
  - For Chrome: Change "webdriver.Edge()" to "webdriver.Chrome()" in KOTH.py

Installation:
  pip install selenium pandas numpy matplotlib prettytable

openpyxl:
  You may be required to install openpyxl for excel reading engine. 
REQUIRED FILES AND DIRECTORIES
-------------------------------

Before running, ensure the following structure exists:

  Project Root/
  ├── KOTH.py                    (Main program)
  ├── Namedata.xlsx              (Player/team registry - REQUIRED)
  ├── round.txt                  (Match input data - REQUIRED)
  ├── NameRenaDataMessenger.py   (Data communication module)
  ├── NameDataReader.py          (Excel data reader module)
  ├── GameStateSaveLoad.py       (State persistence module)
  ├── Color_Msg.py               (Colored output module)
  ├── configs/
  │   └── KOTH.xlsx              (Tournament configuration - OPTIONAL)
  ├── saves/
  │   ├── KOTH/
  │   │   ├── battle/            (Battle data storage)
  │   │   ├── result/            (Result storage)
  │   │   └── gamestate/         (Tournament state checkpoints) [FIND THE FINAL RESULT HERE]
  │   └── ...
  └── seedlog/                   (Game seed logs)


HOW TO RUN THE PROGRAM
----------------------

1. SETUP
   
   a) Install dependencies:
      pip install selenium pandas numpy matplotlib prettytable
   
   b) Download WebDriver:
      - For Edge: Download from https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/
      - For Chrome: Download from https://chromedriver.chromium.org/
      Add the driver to your system PATH or place in the project directory.
   
   c) Prepare input files:
      - Populate Namedata.xlsx with teams and players
      - Create round.txt with initial match data
      - (Optional) Create configs/KOTH.xlsx with custom ranking points and scoring rules


2. BASIC EXECUTION
   
   Open PowerShell or Command Prompt in the project directory and run:
   
      python KOTH.py
   
   This will:
   - Initialize the tournament system
   - Load player and team data from Namedata.xlsx
   - Load configuration from configs/KOTH.xlsx (if present)
   - Recover previous game state (if available)
   - Execute the elimination tournament
   - Generate final standings and export to result.xlsx


3. GAME MODE CONFIGURATION
   
   Edit the GameConfig class in KOTH.py to change tournament mode:
   
   In the GameConfig class, modify GAME_MODE:
      GAME_MODE = 0  # 0 = Elimination (default), 1 = Round Robin (not fully implemented)


4. TOURNAMENT FLOW
   
   The elimination tournament follows this sequence:
   
   Round of 32 → Round of 16 → Quarterfinals → Semifinals → (Bronze Match & Finals)
   
   For each match:
   - Teams are assigned and displayed
   - You will be prompted to confirm (wait_for_yes). Use this time to screenshot namerena battle result.
   - Game data is sent to external system via dataMessenger
   - Game results are received and processed
   - Player statistics are updated
   - If tied, Overtime is automatically triggered
   - Winners advance; losers may be dropped or sent to lower bracket
   - Final standings are calculated and displayed


5. OUTPUT FILES
   
   After completion, the system generates:
   
   - saves/KOTH/gamestate/*      (Tournament state checkpoints - for recovery) [FIND FINAL RESULT HERE]
   - saves/KOTH/battle/*         (Individual match data)
   - saves/KOTH/result/*         (Match result logs)


CONFIGURATION OPTIONS
---------------------

Scoring System (Round Robin mode):
   GameConfig.WINPOINT           = 160   (Win points)
   GameConfig.DRAWPOINT          = 40    (Draw points)
   GameConfig.LOSSPOINT          = 0     (Loss points)
   GameConfig.DIFFPOINT          = 8     (Differential points)
   GameConfig.ELIMINATIONRWD     = 40    (Elimination reward)
   GameConfig.FRATRICIDEPNT      = -20   (Fratricide penalty)

Elimination Rounds:
   GameConfig.ELIMINATION_ROUNDNAMES = [
       "Round of 32", "Round of 16", "Quarterfinals", 
       "Semifinals", "Finals"
   ]

Custom Rankings:
   Modify configs/KOTH.xlsx sheet "ELIM_RANKSCORE" to set ranking points
   for each placement.


TROUBLESHOOTING
---------------

Issue: "WebDriver not found"
Solution: Ensure edgedriver.exe (or chromedriver.exe) is in PATH or place 
          in project directory. Download from the links above.

Issue: "Namedata.xlsx not found"
Solution: Ensure Namedata.xlsx exists in the project root with proper 
          team and player data.

Issue: "No previous game state found"
Solution: This is normal on first run. The system will start a fresh tournament.
          On subsequent runs, it will recover the previous state.

Issue: Tournament pauses at "wait_for_yes"
Solution: This is expected. You must confirm to proceed with the next game.
          Check the game interface and confirm when ready.


SUPPORT & DEBUGGING
-------------------

Enable Debug Mode:
   In the GameConfig class, set DEBUG = True for additional console output.

Check Game State:
   Game progress is saved after each match in saves/KOTH/gamestate/
   You can inspect these files to verify tournament progression.

Manual State Recovery:
   If the program crashes, it will automatically recover from the last 
   saved checkpoint on the next run.


================================================================================
For questions or issues, check the inline code documentation in KOTH.py
================================================================================
