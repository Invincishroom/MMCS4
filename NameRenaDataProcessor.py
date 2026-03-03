import os
import sys
import pandas as pd
from datetime import datetime
main_skills=["backstab_prepare","attack","leach","berserkattack","critical","backstab","comboattack","poison","focus","charge","ironwall","fireball","frostbolt","lightning","earthshock","healskill","resurrect","clone","plague","berserk","purification","curse","illusion","bloodsacrifice","charm","lifewheel","acceleration","deceleration"]
passive_skills=["necromancer","dodge","defend","talisman","laststand","consume","stealth","rebound","guard","counterattack"]
effects=["take_damage","regen","plagued","poisondamage","UN_poison","UN_curse","UN_charm","UN_slowed","UN_hasted","UN_berserked","UN_frozen","lifewheeled","resurrected","zombified","slowed","hasted","berserked","frozen","cursed","charmed","poisoned","death"]
unnumbered_skills=["ironwall","focus","charge","backstab_prepare","illusion","bloodsacrifice","charm","accelerate","decelerate","lifewheel"] #Has no value
summoned_objects=["_demon","_zombie","_phantom"]
summoned_objects_CN = ["使魔", "丧尸", "幻影"]
def is_player_text(char):
    return char in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.·使魔丧尸幻影" #ALL POSSIBLE CHARS
class NameRenaDataProcessor:
    rawdata=[]
    data1=[] #Battle process, format: list
    data2=None #Battle results, format: DataFrame [Name, Score, Kills, Killer, Winner]
    filename="" 
    def __init__(self,gameName, filename, mode=1):
        self.gameName = gameName
        self.filename= os.path.join(sys.path[0], "saves", gameName, "result", filename)
        if not os.path.exists(os.path.dirname(self.filename)):
            os.makedirs(os.path.dirname(self.filename))
        self.mode=mode
    def change_filename(self, filename):
        self.filename = os.path.join(sys.path[0], "saves", self.gameName, "result", filename)
        print(f"Filename changed to {self.filename}")
    def read_data(self, lst_params = None):
        self.process_data1()
        self.process_data2()
        self.copy_results(lst_params = lst_params)
    def copy_results(self, lst_params = None):
        timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        if lst_params is not None:
            self.copyfilename = "_".join(lst_params) + "_" + timestamp + ".xlsx"
        else:
            self.copyfilename = timestamp + ".xlsx"
        self.copyfilename = os.path.join(sys.path[0], "saves", self.gameName, "result", self.copyfilename)
        if not os.path.exists(os.path.dirname(self.copyfilename)):
            os.makedirs(os.path.dirname(self.copyfilename))
        with pd.ExcelWriter(self.copyfilename) as writer:
            df_data1 = pd.DataFrame(self.data1, columns=["Data1"])
            dict_data = {"Data1": df_data1, "Data2": self.data2}
            for sheet_name, df in dict_data.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)

    def process_data2(self):
        df_data2 = pd.read_excel(self.filename, sheet_name="Data2")
        if(len(df_data2.columns) == 5):
            print("Data2 already processed.")
            self.data2 = df_data2
            print(self.data2)
            return
        df_data2.columns = ['Name', 'Score', 'Kills', 'Killer']
        df_data2.insert(0, 'Winner', False)
        drop_index = -1
        for i in range(len(df_data2)):
            if df_data2.iloc[i]['Name'] == '败者':
                drop_index = i
            if drop_index == -1:
                df_data2.loc[i, 'Winner'] = True
            else:
                df_data2.loc[i, 'Winner'] = False
        df_data2 = df_data2.drop(index=drop_index)
        #Reset index
        df_data2.reset_index(drop=True, inplace=True)
        df_data2 = df_data2.replace({"Killer": {"使魔": "_demon", "丧尸": "_zombie", "幻影": "_phantom"}})
        df_data2 = df_data2.astype({'Name': str, 'Score': int, 'Kills': int, 'Killer': str, 'Winner': bool})
        self.data2 = df_data2

    def process_data1(self): #incomplete
        df_data1 = pd.read_excel(self.filename, sheet_name="Data1")
        self.data1 = df_data1.values.tolist()
        #print(self.data1)
        return
        results=[]
        data = self.data1
        linenum=0
        if data is None or len(data) == 0:
            return
        for line in data:
            linenum+=1
            lines=line[0].split(" ")
            for i in range(len(lines)):
                lines[i]=lines[i].strip(",")
            for i in range(len(lines)):
                original_line=lines[i]
                user=""
                skilltype=""
                target=""
                value=0
                while is_player_text(lines[i][0]):
                    user+=lines[i][0]
                    lines[i]=lines[i][1:]
                if(user==""): continue
                elif user=="使魔" or user=="使魔使":
                    user="_demon"
                elif user=="丧尸" or user=="丧尸使":
                    user="_zombie"
                elif user=="幻影" or user=="幻影使":
                    user="_phantom"
                else:
                    user=user.strip("使魔丧尸幻影")
                if(lines[i]=="发起攻击"):
                    skilltype="attack"
                elif(lines[i]=="发起吸血攻击"):
                    skilltype="leach"
                elif(lines[i]=="发起狂暴攻击"):
                    skilltype="berserkattack"
                elif(lines[i]=="发起反击"):
                    skilltype="counterattack"
                elif(lines[i]=="发动会心一击"):
                    skilltype="critical"
                elif(lines[i]=="发动背刺"):
                    skilltype="backstab"
                elif(lines[i]=="被击倒了" or lines[i]=="消失了"):
                    skilltype="death"
                elif(lines[i]=="连击"):
                    skilltype="comboattack"
                elif(lines[i][:2]=="受到"):
                    skilltype="take_damage"
                    lines[i]=lines[i][2:]
                    while is_player_text(lines[i][0]):
                        value=value*10+int(lines[i][0])
                        lines[i]=lines[i][1:]
                elif(lines[i][:4]=="回复体力"):
                    skilltype="regen"
                    lines[i]=lines[i][4:].strip("点")
                    value=int(lines[i])
                elif(lines[i][:4]=="体力减少"):
                    skilltype="plagued"
                    lines[i]=lines[i][4:].strip("%")
                    value=int(lines[i])
                elif(lines[i]=="回避了攻击"):
                    skilltype="dodge"
                elif(lines[i]=="防御"):
                    skilltype="defend"
                elif(lines[i]=="投毒"):
                    skilltype="poison"
                elif(lines[i]=="毒性发作"):
                    skilltype="poisondamage"
                elif(lines[i]=="开始聚气"):
                    skilltype="focus"
                elif(lines[i]=="开始蓄力"):
                    skilltype="charge"
                elif(lines[i]=="发动铁壁"):
                    skilltype="ironwall"
                elif(lines[i][0]=="用"):
                    lines[i]=lines[i][1:]
                    if(lines[i]=="火球术"):
                        skilltype="fireball"
                    elif(lines[i]=="冰冻术"):
                        skilltype="frostbolt"
                    elif(lines[i]=="雷击术"):
                        skilltype="lightning"
                    elif(lines[i]=="地裂术"):
                        skilltype="earthshock"
                    elif(lines[i]=="加速术"):
                        skilltype="accelerate"
                    elif(lines[i]=="减速术"):
                        skilltype="decelerate"
                    elif(lines[i]=="治愈魔法"):
                        skilltype="healskill"
                    elif(lines[i]=="苏生术"):
                        skilltype="resurrect"
                    elif(lines[i]=="分身"):
                        skilltype="clone"
                    elif (lines[i]=="瘟疫"):
                        skilltype="plague"
                    elif (lines[i]=="狂暴术"):
                        skilltype="berserk"
                    elif(lines[i]=="净化"):
                        skilltype="purification"
                    elif(lines[i]=="诅咒"):
                        skilltype="curse"
                    elif(lines[i]=="幻术"):
                        skilltype="illusion"
                    elif(lines[i]=="血祭"):
                        skilltype="bloodsacrifice"
                    elif(lines[i]=="魅惑"):
                        skilltype="charm"
                    elif(lines[i]=="伤害反弹"):
                        skilltype="rebound"
                    elif(lines[i]=="生命之轮"):
                        skilltype="lifewheel"
                    elif(lines[i]=="护身符抵挡了一次死亡"):
                        skilltype="talisman"
                elif(lines[i]=="做出垂死抗争"):
                    skilltype="laststand"
                elif(lines[i][:3]=="吞噬了"):
                    skilltype="consume"
                    lines[i]=lines[i][3:]
                    target=lines[i]
                    if(target=="使魔" or target=="使魔使"):
                        target="_demon"
                    elif target=="丧尸" or target=="丧尸使":
                        target="_zombie"
                    elif target=="幻影" or target=="幻影使":
                        target="_phantom"
                    else:
                        target=target.strip("使魔丧尸幻影")
                elif(lines[i]=="召唤亡灵"):
                    skilltype="necromancer"
                elif(lines[i]=="发动隐匿"):
                    skilltype="stealth"
                elif(lines[i]=="进入迟缓状态"):
                    skilltype="slowed"
                elif(lines[i]=="进入疾走状态"):
                    skilltype="hasted"
                elif(lines[i]=="进入狂暴状态"):
                    skilltype="berserked"
                elif(lines[i]=="被冰冻了"):
                    skilltype="frozen"
                elif(lines[i]=="被诅咒了"):
                    skilltype="cursed"
                elif(lines[i]=="被魅惑了"):
                    skilltype="charmed"
                elif(lines[i]=="中毒"):
                    skilltype="poisoned"
                elif(lines[i][0]=="从"):
                    lines[i]=lines[i][1:]
                    if(lines[i][:2]=="铁壁"):
                        skilltype="UN_ironwall"
                    elif(lines[i][:2]=="中毒"):
                        skilltype="UN_poison"
                    elif(lines[i][:2]=="诅咒"):
                        skilltype="UN_curse"
                    elif(lines[i][:2]=="魅惑"):
                        skilltype="UN_charm"
                    elif(lines[i][:2]=="迟缓"):
                        skilltype="UN_slowed"
                    elif(lines[i][:2]=="疾走"):
                        skilltype="UN_hasted"
                    elif(lines[i][:2]=="狂暴"):
                        skilltype="UN_berserked"
                    elif(lines[i][:2]=="冰冻"):
                        skilltype="UN_frozen"
                elif(lines[i]=="的铁壁被打消了"):
                    skilltype="UN_ironwall"
                elif(lines[i]=="的潜行被识破"):
                    skilltype="UN_backstab_prepare"
                elif(lines[i][:4]=="的体力值"):
                    skilltype="lifewheeled"
                elif(lines[i]=="复活了"):
                    skilltype="resurrected"
                elif(lines[i]=="变成了丧尸"):
                    skilltype="zombified"
                elif(lines[i][:3]=="潜行到"):
                    skilltype="backstab_prepare"
                    target=lines[i][3:].strip("身后")
                elif(lines[i][:2]=="守护"):
                    skilltype="guard"
                    target=lines[i][2:]
                #else: continue
                results.append([user,skilltype,target,value,linenum])
        
        new_results=[]
        for i in range(len(results)):
            user=""
            skilltype=""
            target=""
            value=0
            if(results[i][1]=="take_damage" or results[i][1]=="dodge"):
                target=results[i][0]
                value=results[i][3]
                pos=i
                while pos>0 and results[pos][1] not in main_skills and results[pos][1]!="counterattack" and results[pos][1]!="rebound" and results[pos][1]!="poisondamage":
                    pos-=1
                user=results[pos][0]
                skilltype=results[pos][1]
                if(results[pos][1]=="counterattack" or results[pos][1]=="rebound"):
                    results[pos][1]=""
                if(results[i][1]=="dodge"):
                    skilltype+="_dodged"
                    value=0
                if(results[pos][1]=="poisondamage"):
                    skilltype="poisondamage"
                    while pos>0 and results[pos][1]!="poison":
                        pos-=1
                    user=results[pos][0]
                new_results.append([user,skilltype,target,value,results[i][4]])
            elif (results[i][1]=="death"):
                target=results[i][0]
                skilltype="kill"
                pos=len(new_results)-1
                while pos>=0 and (new_results[pos][2]!=target):
                    if(target != "_demon"):
                        if(new_results[pos][2]=="_demon" and new_results[pos][1]=="lifewheel" or new_results[pos][1]=="plague"): break
                    pos-=1
                user=new_results[pos][0]
                value=new_results[pos][3]
                new_results.append([user,skilltype,target,value,results[i][4]])
            elif(results[i][1]=="regen"):
                target=results[i][0]
                value=results[i][3]
                pos=i
                while pos>0 and results[pos][1]!="talisman" and results[pos][1]!="healskill" and results[pos][1]!="leach":
                    pos-=1
                user=results[pos][0]
                skilltype=results[pos][1]
                if(results[pos][1]=="leach"):
                    skilltype="leach_healself"
                new_results.append([user,skilltype,target,value,results[i][4]])
            elif(results[i][1]=="plagued"):
                target=results[i][0]
                value=results[i][3]
                pos=i
                while pos>0 and results[pos][1]!="plague":
                    pos-=1
                user=results[pos][0]
                skilltype=results[pos][1]
                new_results.append([user,skilltype,target,value,results[i][4]])
            elif results[i][1] in unnumbered_skills:
                new_results.append(results[i])
        self.data1=new_results

if(__name__ == "__main__"):
    processor = NameRenaDataProcessor("HITW","result.xlsx")
    processor.read_data()
