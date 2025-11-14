import znc
import time
import re

class chanperform(znc.Module):
    AUTH_CONFIG = ["command", "channels", "time"]
    
    description = "Runs a command when you’re missing from monitored channels"
    monitoredChannels = set()
    savedConfig = {}
    
    checkInterval = 10
    authCooldown = 30
    
    def GetWebMenuTitle(self):
        return "chanperform"
    
    def OnWebRequest(self, WebSock, sPageName, Tmpl):
        self.ParseConfig()

        if sPageName == "index":
            for i in sorted(self.savedConfig.keys()):
                data = self.savedConfig[i]
                row = Tmpl.AddRow("AuthLoop")
                row["index"] = str(i)
                row["command"] = self.nv[str(i) + "_command"]
                row["channels"] = self.nv[str(i) + "_channels"].replace(", ", "\n").replace(" ", "")
            return True
        
        if sPageName == "edit":
            configKey = WebSock.GetParam("key", False)
            for key in self.AUTH_CONFIG:
                indexKey = f"{configKey}_{key}"
                Tmpl[key] = self.nv[indexKey]
                
            Tmpl['configKey'] = configKey

            if WebSock.IsPost():
                for key in self.AUTH_CONFIG:
                    thisKey = f"{configKey}_{key}"
                    value = WebSock.GetRawParam(key, True)
                    
                    if key == "command":
                        listPerform = [line for line in value.split("\n") if line.strip() != ""]
                        command = ""

                        for cmd in listPerform:
                            command += self.ParseCommand(cmd) + "\n"

                        self.nv[thisKey] = command
                    else :
                        self.nv[thisKey] = value.strip()

                WebSock.Redirect(self.GetWebPath())
                return True
            return True
        
        if sPageName == "delete":
            self.DeleteConfig(WebSock.GetParam("key", False))
            WebSock.Redirect(self.GetWebPath())
            return True

            
        if WebSock.IsPost() and sPageName == "add":
            maxNV = self.CheckMaxNV() + 1
            
            for key in self.AUTH_CONFIG:
                nextKey = f"{maxNV}_{key}"
                value = WebSock.GetRawParam(key, True)
                
                if key == "command":
                    listPerform = [line for line in value.split("\n") if line.strip() != ""]
                    command = ""

                    for cmd in listPerform:
                        command += self.ParseCommand(cmd) + "\n"

                    self.nv[nextKey] = command
                else :
                    self.nv[nextKey] = value.strip()
                
            WebSock.Redirect(self.GetWebPath())
            return True
            
        return True
    
    def OnLoad(self, args, message):
        self.ParseConfig()
        network = self.GetNetwork().GetName()
        self.CreateTimer(AuthTimer, self.checkInterval, 0, network + " AuthTimer", network + " AuthTimer")
        
        return True
              
    def CheckChannels(self):
        now = time.time()
        network = self.GetNetwork()
        self.UpdateMonitoredChannels()
        if not network:
            return
        
        for channel in self.monitoredChannels:
            connectedChannel = network.FindChan(channel)
            if not connectedChannel or not connectedChannel.IsOn():
                for index, row in self.savedConfig.items():
                    channelList = [c.strip() for c in row.get("channels", "").split(",")]
                    if channel in channelList:
                        configIndex = str(index)
                        lastAuth = float(self.nv[configIndex + "_time"])
                        if now - lastAuth >= self.authCooldown:
                            self.RunCommand(configIndex, channel)
                            self.nv[configIndex + "_time"] = str(now)
    
    def RunCommand(self, configIndex, channel):
        network = self.GetNetwork()
        if not network or not network.IsIRCConnected():
            return
        
        command = self.ExpandString(self.nv[configIndex + "_command"])
        
        self.PutModule("Missing from " + channel + ". Perform command sent.")
        self.PutIRC(command)
        
        
    def CheckMaxNV(self):
        maxNV = 0
        for k in self.nv.keys():
            match = re.match(r"(\d+)_", k)
            if match:
                index = int(match.group(1))
                if index > maxNV:
                    maxNV = index
        return maxNV
    
    def DeleteConfig(self, configKey):
        for key in self.AUTH_CONFIG:
            indexKey = f"{configKey}_{key}"
            del self.nv[indexKey]

    def ParseConfig(self):
        self.savedConfig = {}
        for k, v in self.nv.items():
            match = re.match(r"(\d+)_([a-zA-Z]+)", k)
            if not match:
                continue

            index = int(match.group(1))
            field = match.group(2)

            if index not in self.savedConfig:
                self.savedConfig[index] = {}

            self.savedConfig[index][field] = v
        
    # Taken from perform.cpp
    def ParseCommand(self, command):
        if command.startswith("/"):
            command = command[1:]

        tokens = command.split()

        if len(tokens) == 0:
            return command

        if tokens[0].upper() == "MSG":
            command = "PRIVMSG " + " ".join(tokens[1:])
            tokens = command.split()

        if tokens[0].upper() in ["PRIVMSG", "NOTICE"]:
            if len(tokens) >= 3 and not tokens[2].startswith(":"):
                command = f"{tokens[0]} {tokens[1]} :{' '.join(tokens[2:])}"
                
        return command
            
    def UpdateMonitoredChannels(self):
        self.monitoredChannels.clear()

        for i in sorted(self.savedConfig.keys()):
            data = self.savedConfig[i]
            channels = data.get("channels", "")
            
            for rawChannel in channels.split(","):
                channel = rawChannel.strip()
                if channel:
                    self.monitoredChannels.add(channel)
                    

class AuthTimer(znc.Timer):
    def RunJob(self):
        self.GetModule().CheckChannels()