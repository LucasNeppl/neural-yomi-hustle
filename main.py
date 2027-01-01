import keyboard
from mss import MSS
import cv2
import numpy as np
import pyautogui
import time
import math

from controller import PlayerController
from compvision import ComputerVision
from capturewin import WindowCapture

pyautogui.PAUSE = 0     #removes .1 delay between pyautogui actions
currentMatch = "TestingDatav1.65"
move = 1
supervisedCollectingData = False

def running_loop():
    collectingData = True

    target_Window = {"top": 0, "left": 0, "width": 1920, "height": 1080}
    capture = WindowCapture(target_Window)
    vision = ComputerVision(target_Window, capture)
    control = PlayerController(target_Window, vision, capture, "left")

    time.sleep(3) #Pause to switch to correct Screen
    totalTime = 0
    start = time.perf_counter_ns()
    while keyboard.is_pressed('q') == False: #run until q is pressed
        
        #main attack loop
        control.findButtons()
        control.findPlayersState()
        scoreArray = control.gatherAttackScores()
        
        if collectingData:
            saveScore (scoreArray, control)
        ns_duration = (time.perf_counter_ns() - start) / 1e9
        totalTime += ns_duration
        print(f"Full Loop time: {ns_duration:.9f} sec")
        print(f"totalTime: {totalTime:.9f} sec")
            


def saveScore (scoreArray, control):
    global currentMatch
    global move
    global supervisedCollectingData

    if supervisedCollectingData:
        print("Score Ready to be Saved Press 1 to Save+Continue or 3 to Save+quit or 5 to Redo or q to quit")
        while keyboard.is_pressed('q') == False and keyboard.is_pressed('1') == False and keyboard.is_pressed('3') == False and keyboard.is_pressed('5') == False:
            time.sleep(.05)
        if keyboard.is_pressed('1') or keyboard.is_pressed('3'):
            np.save("data/"+ currentMatch + "_" + str(move), scoreArray)
            move += 1
        if keyboard.is_pressed('q') or keyboard.is_pressed('3'):
            raise Exception("Chose to quit")
    else:
        np.save("data/"+ currentMatch + "_" + str(move), scoreArray)
        move += 1
        print(move)
        control.randMove()

    
    



if __name__ == "__main__":
    
    running_loop()
