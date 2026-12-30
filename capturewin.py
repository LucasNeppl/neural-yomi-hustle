import keyboard
from mss import MSS
import cv2
import numpy as np
import pyautogui
import time
import math

class WindowCapture:
    def __init__(self, target_Window):
        self.window = target_Window
        self.scale_x = target_Window["width"] / 1920 #For example if window is 960x540 then scale_x = 0.5 and scale_y = 0.5
        self.scale_y = target_Window["height"] / 1080
        self.sct = MSS()
        self.readyPixelRegion = {"top": 5, "left": 1915, "width": 1, "height": 1}


    def getGray(self): #Format raw_frame[y][x][0]
        return cv2.cvtColor(self.getRaw(), cv2.COLOR_BGR2GRAY)

    def getRawAndGray(self):
        rawImg = self.getRaw()
        return rawImg, cv2.cvtColor(rawImg, cv2.COLOR_BGR2GRAY)

    def getRaw(self): #Format raw_frame[y][x][0]
        return np.array(self.sct.grab(self.window))    


    
    def getScale(self): #returns x, y
        return self.scale_x, self.scale_y


    
    def getWindow(self): #returns window
        return self.window

    def getReadyPixel(self):
        return np.array(self.sct.grab(self.readyPixelRegion))[0][0]
    