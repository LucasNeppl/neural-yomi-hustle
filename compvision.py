import keyboard
from mss import MSS
import cv2
import numpy as np
import pyautogui
import time
import math

from capturewin import WindowCapture
from assets import yomiTXT_NUM, yomiTXT_f

class ComputerVision:
    def __init__(self, target_Window, capture):
        self.capture = capture
        self.window = target_Window
        self.scale_x = target_Window["width"] / 1920 #For example if window is 960x540 then scale_x = 0.5 and scale_y = 0.5
        self.scale_y = target_Window["height"] / 1080
        self.btnPadding = 24 * self.scale_x # how many pixels away from corner to click 24 is middle for default 48x48 buttons also important as pixel differences can add up but only to a small amount
        self.distBtwnBtns = 51 * self.scale_x # how many pixels between buttons
        self.leftDefaultPos = [925, 565]
        self.rightDefaultPos = [1000, 565]


    def findButtons(self, side, gray_frame): #returns np.array(attackOptions), np.array(attackButtonsPos), [x, y] with x,y being Lockin pos
        attackOptions = []
        attackButtonsPos = []
        
        if side == "left":
            start_x = self.window["left"] + 16 * self.scale_x
            nextGroupXDist = 162 * self.scale_x
        elif side == "right":
            start_x = self.window["left"] + self.window["width"] - (20 + 150) * self.scale_x #right side are 20 pixels away not 16 and the 150 is get to the 1st button
            nextGroupXDist  = -162 * self.scale_x
        start_y = self.window["top"] + 879 * self.scale_y

        currentgroupx = start_x

        m = 0
        for i in range(5):# 5 groups
            for j in range(9): # 9 buttons in each group
                x = math.ceil(currentgroupx + (j % 3) * self.distBtwnBtns + self.btnPadding) # Modulus gives 0 1 2 0 1 ...
                y = math.ceil(start_y + (j // 3) * self.distBtwnBtns + self.btnPadding) #floor division gives 0 0 0 1 1 1 2 ...
                if gray_frame[y][x] != 12: # if not background color then it is a button
                    attackButtonsPos.append([x,y]) # save the button position
                    m += 1
                else:
                    break

            attackOptions.append(m)# save amount of buttons in each group
            m = 0
            currentgroupx += nextGroupXDist #move to the next group of buttons

        #finally add hold button option
        x = math.ceil(currentgroupx + self.btnPadding)
        y = math.ceil(start_y + self.btnPadding)
        attackButtonsPos.append([x,y])
        attackOptions.append(1)

        # Set lock in button
        y = math.ceil(y - self.distBtwnBtns)

        return np.array(attackOptions), np.array(attackButtonsPos), [x, y] # last array is pos of lock in btn



    def getHealth(self, gFrame, lHealth, rHealth): #returns [leftHealth, rightHealth]
            
            leftHealth = lHealth
            rightHealth = rHealth
            y_MidHealthbar = self.window["top"] + 85 # Roughly middle of healthbar
            x_LeftHealthbarStart = self.window["left"] + 225 # this includes some padding 
            x_LeftHealthbarEnd = self.window["left"] + 885
            x_RightHealthbarStart = self.window["left"] + 1695 # note that right's heath bar goes from right to left
            x_RightHealthbarEnd = self.window["left"] + 1034
            for x in range(x_LeftHealthbarStart, x_LeftHealthbarEnd): #find first pixel of normal healthbar
                if gFrame[y_MidHealthbar][x] == 204:
                    healthBar = 1-((x-x_LeftHealthbarStart)/(x_LeftHealthbarEnd-x_LeftHealthbarStart))# essentially if it was found 1/4 way through is would set healthBar to .75
                    if (healthBar < (leftHealth - .025)): #Only update if health difference is larger than 2.5%
                        leftHealth = healthBar
                    break
    
            for x in range(x_RightHealthbarStart, x_RightHealthbarEnd, -1): #find first pixel of normal healthbar
                if gFrame[y_MidHealthbar][x] == 204:
                    healthBar = 1-((x_RightHealthbarStart-x)/(x_RightHealthbarStart-x_RightHealthbarEnd))# essentially if it was found 1/4 way through is would set healthBar to .75
                    if (healthBar < (rightHealth - .025)): #Only update if health difference is larger than 2.5%
                        rightHealth = healthBar
                    break
             
            return [leftHealth, rightHealth]



    def getScoreOfAttack(self, leftPlayerState, rightPlayerState):#returns attackData as array[8] 
        # #any missing set to zero (common for *_damage or *_hit since ussually only one character will land attack)
        # moveDataFormat = [ #format follows top to bottom left to right when looking at screenshot
        #     0, #0 left_damage (as in damage left player took)
        #     200, #1 right_damage
        #     13, #2 left_ready
        #     40, #3 right_ready
        #     7, #4 left_hit
        #     0, #5 right_hit
        #     200, #6 X_dif (Always Posistive X distance between both players predictions)
        #     80, #7 Y_dif (Always Posistive Y distance between both players predictions)
        # ] #add off some way to indicate off the ground potentially? as that can be disadvantaguoes 
        
        attackData = np.zeros(8) #Array of move data

        raw_frame, gray_frame = self.capture.getRawAndGray()

        #damage is found by looking at healthbar 
        healthState = self.getHealth(gray_frame, leftPlayerState[0], rightPlayerState[0])
        attackData[0] = leftPlayerState[0] - healthState[0]
        attackData[1] = rightPlayerState[0] - healthState[1]

        #ready and hit frame found via template matching text (passes in grayframe cropped to the area we want)
        cropped_g_frame = gray_frame[270:291, 825:920]
        attackData[2] = self.getTextOneWindow(cropped_g_frame) # left ready
        cropped_g_frame = gray_frame[270:291, 1197:1250]
        attackData[3] = self.getTextOneWindow(cropped_g_frame) # right ready
        cropped_g_frame = gray_frame[300:321, 825:920]
        attackData[4] = self.getTextOneWindow(cropped_g_frame) # left hit
        cropped_g_frame = gray_frame[300:321, 1197:1250]
        attackData[5] = self.getTextOneWindow(cropped_g_frame) # right hit
        
        attackData[6], attackData[7] = self.getGhostPos(raw_frame[200:-200, 10:-10], [200, 10])

        return attackData



    def getGhostPos(self, rawFrame, buffer): #Given rawFrame returns X_dif, Y_dif
        mask = self.ghostFilter(rawFrame)
        try:
            minX, maxX, minY, maxY = self.minMaxXY(mask, buffer)
            X_dif = (maxX-minX) - 110
            Y_dif = (maxY-minY) - 120
        except Exception as e:
            X_dif = abs(self.rightDefaultPos[0] - self.leftDefaultPos[0])
            Y_dif = abs(self.rightDefaultPos[1] - self.leftDefaultPos[1])
        
        if Y_dif < 45: # for small Y difs assume zero
            Y_dif = 0 
        if X_dif < 35: #This is true when only 1 prediction ghost found aka other is offscreen
            X_dif = 1000

        return X_dif, Y_dif



    def getTextOneWindow(self, target_Image): # returns result (number)
        # Uses CV2 template matching
        # logic could be harder and slow down for trying to do custom scale so start with just one window logic

        #First scan for 'f' to where digits are located
        result = 0
        threshold = 0.15
        res = cv2.matchTemplate(target_Image, yomiTXT_f, cv2.TM_SQDIFF) #Scans for f
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res) # get results from scane
        if (min_val > threshold):
            return 0 #if no match return 0 
        top_left_x = min_loc #If match is found save posistion 
        w, h = target_Image.shape[::-1] #get shape/size
        crop_Digit1 = target_Image[0:h, top_left_x-36:top_left_x-22] #Leave Y untouched and crop the 14 pixels wide number 
        crop_Digit2 = target_Image[0:h, top_left_x-18:top_left_x-4] #Leave Y untouched and crop the 14 pixels wide number 
        res1 = cv2.matchTemplate(yomiTXT_NUM, crop_Digit1, cv2.TM_SQDIFF) # Note here the template is our cropped image
        res2 = cv2.matchTemplate(yomiTXT_NUM, crop_Digit2, cv2.TM_SQDIFF) # Note here the template is our cropped image
        min_val1, max_val1, min_loc1, max_loc1 = cv2.minMaxLoc(res1)
        min_val2, max_val2, min_loc2, max_loc2 = cv2.minMaxLoc(res2)
        if (min_val1 < threshold): #only runs when program is confident the number is 2 digits
            top_left_x = min_loc1 #Saves posistion of where match is found 
            result += 10 * (top_left_x // 18) # converts from array posistion to number then 10* since it's ten's digit
        top_left_x = min_loc2
        result += (top_left_x // 18)
        return result



    def ghostFilter(self, img): # Given img returns boolean array
        wGhost = [6, 154, 5, 255] 
        lGhost = [6, 101, 154, 255] 
        bWGhost = [106, 142, 0, 255] 
        rWGhost = [0, 149, 106, 255] 
        bLGhost = [106, 90, 105, 255] 
        rLGhost = [0, 96, 255, 255]
        result = np.all(img == wGhost, axis=-1) | np.all(img == lGhost, axis=-1) | np.all(img == bWGhost, axis=-1) | np.all(img == rWGhost, axis=-1) | np.all(img == bLGhost, axis=-1) | np.all(img == rLGhost, axis=-1)
        return result


    
    def minMaxXY(self, a, buffer): #Given Bool Array a returns minX, maxX, minY, maxY
        minXAxis, maxXAxis = np.minmax(a, 0)
        minYAxis, maxYAxis = np.minmax(a, 1)
        minX, maxX = np.nonzero(maxXAxis)[0][[0, -1]] # returns array of indexes,   [0] turning them into just indexes then [0,-1] returning first and last
        minY, maxY = np.nonzero(maxYAxis)[0][[0, -1]] # returns array of indexes,   [0] turning them into just indexes then [0,-1] returning first and last
        return minX.item() + buffer[1], maxX.item() + buffer[1], minY.item() + buffer[0], maxY.item() + buffer[0]



    def getCurrentPos(self, raw_frame, buffer): #Given raw_frame returns minXB, minYB, minXR, minYR
        leftBlueCenter = [105, 0, 254, 255]
        rightRedCenter = [255, 0, 104, 255]
        leftBlueMask = np.all(raw_frame == leftBlueCenter, axis=-1)
        rightRedMask = np.all(raw_frame == rightRedCenter, axis=-1)
        leftFound = False
        rightFound = False

        fallBackBuffer = [275, 30] #if can't locate center dot/particle this is used to try locating player shape
        try:
            minXB, maxXB, minYB, maxYB = self.minMaxXY(leftBlueMask, buffer)
            minXB += 6 
            minYB += 6
            leftFound = True
        except Exception as e:
            try:
                fallback_raw_frame = raw_frame[75:-75, :]
                leftBlue = [255, 0, 0, 255]
                fallbackLeftBlueMask = np.all(fallback_raw_frame == leftBlue, axis=-1)
                minXB, maxXB, minYB, maxYB = self.minMaxXY(fallbackLeftBlueMask, fallBackBuffer)
                minXB += 55
                minYB += 60
                leftFound = True
            except Exception as e:
                minXB = 925
                minYB = 565
                print("Failed to locate Left pos")
        try:
            minXR, maxXR, minYR, maxYR = self.minMaxXY(rightRedMask, buffer)
            minXR += 6 
            minYR += 6 
            rightFound = True
        except Exception as e:
            try:
                fallback_raw_frame = raw_frame[75:-75, :]
                rightRed = [0, 0, 255, 255]
                fallbackRightRedMask = np.all(fallback_raw_frame == rightRed, axis=-1)
                minXR, maxXR, minYR, maxYR = self.minMaxXY(fallbackRightRedMask, fallBackBuffer)
                minXR += 55 
                minYR += 60 
                rightFound = True
            except Exception as e:
                minXR = 1000
                minYR = 565
                print("Failed to locate right pos")
        if not(leftFound or rightFound):
            print("Unable to find pos of both player, Defaults used but likely did not capture screen or other error")
        
        self.leftDefaultPos[0] = minXB
        self.leftDefaultPos[1] = minYB
        self.rightDefaultPos[0] = minXR
        self.rightDefaultPos[1] = minYR
        return minXB, minYB, minXR, minYR


