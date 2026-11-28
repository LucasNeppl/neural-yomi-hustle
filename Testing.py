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



def running_loop():
    target_Window = {"top": 0, "left": 0, "width": 1920, "height": 1080}
    capture = WindowCapture(target_Window)
    vision = ComputerVision(target_Window, capture)
    control = PlayerController(target_Window, vision, capture, "left")

    time.sleep(4) #Pause to switch to correct Screen

    while keyboard.is_pressed('q') == False: #run until q is pressed
        
        #main attack loop
        control.findButtons
        control.findPlayersState
        scoreArray = control.gatherAttackScores

        time.sleep(4) 



def testing_screenshot():
    target_window = {"top": 0, "left": 0, "width": 1920, "height": 1080}
    #Format raw_frame[y][x][0]
    
    # gray scale shape is (1080, 1920)
    # background is 12

    time.sleep(5)
    sct = MSS()
    raw_frame = np.array(sct.grab(target_window)) #grab the screen. In format of R, G, B, A
    gray_frame = cv2.cvtColor(raw_frame, cv2.COLOR_BGR2GRAY) # converts to gray scale single value
    cv2.imshow('GrayFrame: ', raw_frame)
    while keyboard.is_pressed('q') == False: #run until q is pressed

        if cv2.waitKey(25) & 0xFF == ord("q"):
            cv2.destroyAllWindows()
            break



if __name__ == "__main__":
    
    running_loop()
    # testing_screenshot()
