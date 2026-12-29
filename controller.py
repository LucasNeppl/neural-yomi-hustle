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
        intialLoop = True
        attackScore = []
        for i in range(len(self.leftAttackButtonsPos)):
            if keyboard.is_pressed('q'): #Break loop if q pressed
                break
            lx, ly = self.leftAttackButtonsPos[i] #Grab coordinates from array
            pyautogui.click(lx, ly) #Click at coordinates
            for j in range(len(self.rightAttackButtonsPos)):
                if keyboard.is_pressed('q'): #Break loop if q pressed
                    break
                rx, ry = self.rightAttackButtonsPos[j] #Grab coordinates from array
                print(f"Attack Button {i + 1}, {j + 1}: Left X={lx}, Y={ly}; Right X={rx}, Y={ry}")# for Testing

                if intialLoop:
                    pyautogui.click(rx, ry)
                    time.sleep(.2)
                    raw_frame, gray_frame = self.capture.getRawAndGray()
                    

                
                pyautogui.click(rx, ry)
                start = time.perf_counter_ns()
                waiting = True

                end = time.perf_counter_ns()
                ns_duration = (end - start)/ 1e9
                raw_frame, gray_frame = self.capture.getRawAndGray()
                time.sleep(.2) #normally set to .125 temporarily set higher for testing to ensure rendered frames

                attackScore.append(self.vision.getScoreOfAttack(self.leftPlayerState, self.rightPlayerState, raw_frame, gray_frame))
                # 1/8 second delay so this renders 8 attacks per second. This get almost all attacks rendered (>=97.5%) (but i think it's possible for some to be too slow still)
                # when adding screenshot grabbing could make run faster on some attacks and guarantee all attacks render but either way when you have max or close to max it is slow like 1:30 to 2 minutes
                # could try to improve game performance to get maybe 10 per second but again this is kinda minor 
                # but those chnages and other could add up so idk but im really running into the fabled n^2 boogy man

        return np.array(attackScore)