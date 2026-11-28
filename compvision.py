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
        self.btnpadding = 24 * self.scale_x # how many pixels away from corner to click 24 is middle for default 48x48 buttons also important as pixel differences can add up but only to a small amount
        self.distBtwnBtns = 51 * self.scale_x # how many pixels between buttons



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
                x = math.ceil(currentgroupx + (j % 3) * self.distBtwnBtns + self.padding) # Modulus gives 0 1 2 0 1 ...
                y = math.ceil(start_y + (j // 3) * self.distBtwnBtns + self.padding) #floor division gives 0 0 0 1 1 1 2 ...
                if gray_frame[y][x] != 12: # if not background color then it is a button
                    attackButtonsPos.append([x,y]) # save the button position
                    m += 1
                else:
                    break

            attackOptions.append(m)# save amount of buttons in each group
            m = 0
            currentgroupx += nextGroupXDist #move to the next group of buttons

        #finally add hold button option
        x = math.ceil(currentgroupx + self.padding)
        y = math.ceil(start_y + self.padding)
        attackButtonsPos.append([x,y])
        attackOptions.append(1)

        # Set lock in button
        y = math.ceil(y - self.distBtwnBtns)

        return np.array(attackOptions), np.array(attackButtonsPos), [x, y] # last array is pos of lock in btn



    def getHealth(self, gFrame, lHealth, rHealth): #returns [leftHealth, rightHealth]
            leftHealth = lHealth
            rightHealth = rHealth
            y_MidHealthbar = self.window["top"] + math.ceil(self.scale_y * 78) # Roughly middle of healthbar
            x_LeftHealthbarStart = self.window["left"] + math.ceil(self.scale_x * 230) # this includes some padding 
            x_LeftHealthbarEnd = self.window["left"] + math.floor(self.scale_x * 880)
            x_RightHealthbarStart = self.window["left"] + math.floor(self.scale_x * 1680) # note that right's heath bar goes from right to left
            x_RightHealthbarEnd = self.window["left"] + math.ceil(self.scale_x * 1040)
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



    def getScoreOfAttack(self, leftPlayerState, rightPlayerState):#In Progress returns attackData as array[8] 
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
        
        attackData = np.zeros[8] #Array of move data

        gray_frame = self.capture.getGray()

        #damage is found by looking at healthbar 
        healthState = self.getHealth()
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

        #

        return attackData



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



    def getPos(): #In Progress
        #masked image should be all black or white pixels
        kernel = np.ones((5,5),np.uint8)
        opening = cv2.morphologyEx(masked_img, cv2.MORPH_OPEN, kernel)
