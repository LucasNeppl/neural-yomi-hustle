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
        control.findButtons()
        control.findPlayersState()
        start = time.perf_counter_ns()
        scoreArray = control.gatherAttackScores()
        ns_duration = (time.perf_counter_ns() - start) / 1e9
        print(f"Converted ns: {ns_duration:.9f} sec")
        print(np.shape(scoreArray))


          
if __name__ == "__main__":
    
    running_loop()
