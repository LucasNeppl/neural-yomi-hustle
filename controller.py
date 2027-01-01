import keyboard
from mss import MSS
import cv2
import numpy as np
import pyautogui
import time
import math

from compvision import ComputerVision
from capturewin import WindowCapture

class PlayerController:
    def __init__(self, target_Window, vision, capture, player):
        self.player = player
        self.capture = capture
        self.vision = vision
        self.window = target_Window
        self.scale_x = target_Window["width"] / 1920 #For example if window is 960x540 then scale_x = 0.5 and scale_y = 0.5
        self.scale_y = target_Window["height"] / 1080

        self.leftPlayerState = [1, 925, 565]
        self.rightPlayerState = [1, 1000, 565]

        self.leftAttackOptions = []
        self.leftAttackButtonsPos = []
        self.rightAttackOptions = []
        self.rightAttackButtonsPos = []

        self.lockInLeft = [-1, -1]
        self.lockInRight = [-1, -1]



    def findButtons(self): # Assigns attack options, Posistions and Lockin[x, y]
        grayFrame = self.capture.getGray()
        self.leftAttackOptions, self.leftAttackButtonsPos, self.lockInLeft = self.vision.findButtons("left", grayFrame)
        self.rightAttackOptions, self.rightAttackButtonsPos, self.lockInRight = self.vision.findButtons("right", grayFrame)
        if 4 > (len(self.leftAttackButtonsPos)+len(self.rightAttackButtonsPos)):
            raise Exception("Less than 4 move options")



    def findPlayersState(self): #Updates players state
        # exPlayerState = [
            #     .89 #playerHealth
            #     800 #X
            #     200 #Y
            # ]
        # lx, ly = self.leftAttackButtonsPos[len(self.leftAttackButtonsPos)-1] #Grab coordinates from array
        # rx, ry = self.rightAttackButtonsPos[len(self.rightAttackButtonsPos)-1] #Grab coordinates from array
        # pyautogui.click(lx, ly) #Click at coordinates
        # pyautogui.click(rx, ry) #Click at coordinates
        pyautogui.press('8') # toggle ghosts off/on
        time.sleep(.25)#Very short pause
        raw_frame, gray_frame = self.capture.getRawAndGray()
        pyautogui.press('8')
        time.sleep(.25)
        self.leftPlayerState[0], self.rightPlayerState[0] = self.vision.getHealth(gray_frame, self.leftPlayerState[0], self.rightPlayerState[0])
        self.leftPlayerState[1], self.leftPlayerState[2], self.rightPlayerState[1], self.rightPlayerState[2] = self.vision.getCurrentPos(raw_frame[200:-200, 30:-30], [200, 30])




    def gatherAttackScores(self): #Iterates through attack Returns attackScore
        global potentialErrors
        potentialErrors = 0
        try:
            attackScore = []
            for i in range(len(self.leftAttackButtonsPos)):
                if keyboard.is_pressed('q'): #Break loop if q pressed
                    break
                lx, ly = self.leftAttackButtonsPos[i] #Grab coordinates from array
                pyautogui.click(lx, ly) #Click at coordinates
                time.sleep(.2)# to ensure no weird behavior from clicking too fast

                lastPixel = self.capture.getReadyPixel()
                rx, ry = self.rightAttackButtonsPos[0]
                pyautogui.click(rx, ry)

                for j in range(1, len(self.rightAttackButtonsPos)):
                    rx, ry = self.rightAttackButtonsPos[j] #Grab coordinates from array
                    start = time.perf_counter_ns()

                    lastPixel = self.waitTillRendered(lastPixel)

                    raw_frame, gray_frame = self.capture.getRawAndGray()
                    pyautogui.click(rx, ry)
                    attackScore.append(self.vision.getScoreOfAttack(self.leftPlayerState, self.rightPlayerState, raw_frame, gray_frame))
                    
                lastPixel = self.waitTillRendered(lastPixel)

                raw_frame, gray_frame = self.capture.getRawAndGray()
                attackScore.append(self.vision.getScoreOfAttack(self.leftPlayerState, self.rightPlayerState, raw_frame, gray_frame))

            lAttacks = len(self.leftAttackButtonsPos)
            rAttacks = len(self.rightAttackButtonsPos)
            npAttackScores = np.array(attackScore)
            self.checkData(np.array(npAttackScores), max(lAttacks, rAttacks))
            LbyRAttackScores = npAttackScores.reshape(lAttacks, rAttacks, 8)
            return LbyRAttackScores
        except Exception as E:
            print(E)
            print("Failed to GatherScore Press 0 to retry or q stop excuting")
            while keyboard.is_pressed('q') == False and keyboard.is_pressed('0') == False:
                time.sleep(.01)

            if keyboard.is_pressed('0'):
                return self.gatherAttackScores()
            else:
                raise Exception("Failed to GatherScore: Chose to quit")    
            
            
    def checkData(self, attackScore, likelyDupes):
        values, counts = np.unique(attackScore, axis=0, return_counts=True)
        uniqueMoves = counts.size + (likelyDupes*2)
        if uniqueMoves > (attackScore.shape[0] * .5): #if more than 50% percent unique values date is valid  else Raise Exception (Mirror Matchups and intrupting oppenents move are what causes most of these)
            print("Valid Data")
        else:
            print(uniqueMoves)
            print(counts.size)
            print(attackScore.shape[0] * .5)
            print(counts)
            raise Exception("Invalid Data")
        

    def waitTillRendered(self, lastPixel):
        start = time.perf_counter_ns()
        while (True):
            pixel = self.capture.getReadyPixel()
            if not(np.array_equal(pixel, lastPixel) | np.array_equal(pixel, [15, 12, 11, 255])):
                return pixel
            if (time.perf_counter_ns() - start) / 1e9 > .25:
                global potentialErrors
                potentialErrors += 1
                print("Took over .25 Seconds to update. Should happen less than 1 in 100 times")
                if potentialErrors >= 10:
                    raise Exception("10 slow or failed renders while executing")
                return pixel

    def randMove(self):
        lx, ly = self.leftAttackButtonsPos [np.random.randint(0, len(self.leftAttackButtonsPos))]
        pyautogui.click(lx, ly)
        rx, ry = self.rightAttackButtonsPos[np.random.randint(0, len(self.rightAttackButtonsPos))]
        pyautogui.click(rx, ry)

        lx, ly = self.lockInLeft 
        pyautogui.click(lx, ly)
        rx, ry = self.lockInRight 
        pyautogui.click(rx, ry)
        time.sleep(4)
  