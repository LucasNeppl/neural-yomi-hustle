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
    control.findButtons()
    control.findPlayersState()
    # print(control.leftPlayerState)
    # print(control.rightPlayerState)
    # scoreArray = control.gatherAttackScores
    while keyboard.is_pressed('q') == False: #run until q is pressed
        try:
            start = time.perf_counter_ns()
            pixel = capture.getReadyPixel()
            ns_duration = time.perf_counter_ns() - start
            print(f"Time pixel: {ns_duration / 1e9:.9f} sec")
            start = time.perf_counter_ns()
            pixel = capture.getReadyPixel()
            ns_duration = time.perf_counter_ns() - start
            print(f"Time pixel: {ns_duration / 1e9:.9f} sec")
            start = time.perf_counter_ns()
            attackScores = testingGatherLoop(control.leftAttackButtonsPos, control.rightAttackButtonsPos, control.leftPlayerState, control.rightPlayerState, capture, vision)
            end = time.perf_counter_ns()
            ns_duration = end - start
            print(f"Loop Time: {ns_duration / 1e9:.9f} sec")
            np.set_printoptions(precision=4, suppress=True)
            print(attackScores)
            print(np.shape(attackScores))
            
        except Exception as e:
            print(e)
            # image = capture.getRaw()
            # cv2.imshow('Image: ', image)
            # cv2.waitKey()
            # cv2.destroyAllWindows()


        while keyboard.is_pressed('1') == False and keyboard.is_pressed('q') == False:
            time.sleep(.1)

def testingGatherLoop(leftAttackButtonsPos, rightAttackButtonsPos, leftPlayerState, rightPlayerState, capture, vision):
    attackScore = []
    totalTime = 0 
    wait = False
    forcedToWait = 0
    for i in range(len(leftAttackButtonsPos)):
        if keyboard.is_pressed('q'): #Break loop if q pressed
            break
        lx, ly = leftAttackButtonsPos[i] #Grab coordinates from array
        pyautogui.click(lx, ly) #Click at coordinates
        time.sleep(.2)# to ensure no weird behavior from clicking too fast

        lastPixel = capture.getReadyPixel()
        rx, ry = rightAttackButtonsPos[0]
        pyautogui.click(rx, ry)

        for j in range(1, len(rightAttackButtonsPos)):
            rx, ry = rightAttackButtonsPos[j] #Grab coordinates from array
            # print(f"Attack Button {i + 1}, {j + 1}: Left X={lx}, Y={ly}; Right X={rx}, Y={ry}")# for Testing            
            start = time.perf_counter_ns()
            while (True):
                pixel = capture.getReadyPixel()
                if not(np.array_equal(pixel, lastPixel) | np.array_equal(pixel, [15, 12, 11, 255])):
                    lastPixel = pixel
                    break
                if not(wait):
                    forcedToWait += 1
                    wait = True
                if (time.perf_counter_ns() - start) / 1e9 > .25:
                    print("Took too long")
                    lastPixel = pixel
                    break
                time.sleep(.001)

            totalTime += (time.perf_counter_ns() - start) / 1e9
            wait = False
            
            raw_frame, gray_frame = capture.getRawAndGray()
            pyautogui.click(rx, ry)
            attackScore.append(vision.getScoreOfAttack(leftPlayerState, rightPlayerState, raw_frame, gray_frame))
            
        while (True):
                pixel = capture.getReadyPixel()
                if not(np.array_equal(pixel, lastPixel) | np.array_equal(pixel, [15, 12, 11, 255])):
                    lastPixel = pixel
                    break
                time.sleep(.001)
        raw_frame, gray_frame = capture.getRawAndGray()
        attackScore.append(vision.getScoreOfAttack(leftPlayerState, rightPlayerState, raw_frame, gray_frame))
    print("time spent waiting on game", totalTime)
    print(forcedToWait)
    return np.array(attackScore)

# def waitTillRendered(vision, lastPixel):
#     background = [15, 12, 11, 255]
#     while (True):
#         pixel = capture.getReadyPixel()
#         if (np.array_equal(pixel, lastPixel) | np.array_equal(pixel, background)){
#             lastPixel = pixel
#             break
#         }
#         time.sleep(.001)


def testing_screenshot():
    target_window = {"top": 0, "left": 0, "width": 1920, "height": 1080}
    #Format raw_frame[y][x][0]
    
    # gray scale shape is (1080, 1920)
    # background is 12

    time.sleep(5)
    sct = MSS()
    raw_frame = np.array(sct.grab(target_window)) #grab the screen. In format of R, G, B, A
    gray_frame = cv2.cvtColor(raw_frame, cv2.COLOR_BGR2GRAY) # converts to gray scale single value
    cv2.imshow('GrayFrame: ', gray_frame)
    cv2.waitKey()
    cv2.destroyAllWindows() 

def testingGetTextOneWindow(self, target_Image): # returns result (number)
        yomiTXT_f = "dummyval"
        yomiTXT_NUM = "dummyval"
        
        # Uses CV2 template matching
        #First scan for 'f' to where digits are located
        start = time.perf_counter_ns()
        result = 0
        threshold = .8

        # cv2.imshow("testingPreCheck", target_Image)
        # cv2.waitKey()
        # cv2.destroyAllWindows()

        res = cv2.matchTemplate(target_Image, yomiTXT_f, cv2.TM_CCOEFF_NORMED) #Scans for f
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res) # get results from scan
        print(max_val)
        print(max_loc)

        
        if (max_val < threshold):
            return 0 #if no match return 0 
        top_left_x = max_loc[0] #If match is found save posistion 
        crop_Digit1 = target_Image[:, top_left_x-36:top_left_x-21] #Leave Y untouched and crop the 14 pixels wide number 
        crop_Digit2 = target_Image[:, top_left_x-18:top_left_x-3] #Leave Y untouched and crop the 14 pixels wide number 
        res1 = cv2.matchTemplate(yomiTXT_NUM, crop_Digit1, cv2.TM_CCOEFF_NORMED) # Note here the template is our cropped image
        res2 = cv2.matchTemplate(yomiTXT_NUM, crop_Digit2, cv2.TM_CCOEFF_NORMED) # Note here the template is our cropped image
        min_val1, max_val1, min_loc1, max_loc1 = cv2.minMaxLoc(res1)
        min_val2, max_val2, min_loc2, max_loc2 = cv2.minMaxLoc(res2)

        # cv2.imshow("testing", crop_Digit1)
        # cv2.waitKey()
        # cv2.destroyAllWindows()
        # cv2.imshow("testing", crop_Digit2)
        # cv2.waitKey()
        # cv2.destroyAllWindows()
        print(max_val1)
        print(max_loc1)
        print(max_loc2)
        print(np.shape(crop_Digit1))
        print(np.shape(crop_Digit2))

        if (max_val1 > threshold): #only runs when program is confident the number is 2 digits
            top_left_x = max_loc1[0] #Saves posistion of where match is found 
            result += 10 * (top_left_x // 18) # converts from array posistion to number then 10* since it's ten's digit
        top_left_x = max_loc2[0]
        result += (top_left_x // 18)

        end = time.perf_counter_ns()
        ns_duration = end - start
        print(f"Converted ns: {ns_duration / 1e9:.9f} sec")
        return result    

def test_templateMatching(target_Image):
    pass
    # result = 1
    # threshold = 0.15
    # res = cv2.matchTemplate(target_Image, yomiTXT_f, cv2.TM_SQDIFF) #Scans for f
    # min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res) # get results from scane
    # if (min_val > threshold):
    #     return 0 #if no match return 0 

def showImg(img):
    cv2.imshow("testing", img)
    cv2.waitKey()
    cv2.destroyAllWindows()

def timeCode():
    start = time.perf_counter_ns()

    ns_duration = (time.perf_counter_ns() - start) / 1e9
    print(f"Converted ns: {ns_duration:.9f} sec")
    
def test_ghost_filter():# ran in a Insanely fast 17.1 seconds just 100x slower than improved so stick to improved.(also this probably suggests method found is actually pretty good)
    #Use filter and have hsv range and do this for normal and both potential overlay's to get 1/0 mask then bitwise or the matrixs to get final matrix which just needs to be processed to find actual pos and center (:
    target_Window = {"top": 0, "left": 0, "width": 1920, "height": 1080}
    capture = WindowCapture(target_Window)
    vision = ComputerVision(target_Window, capture)

    time.sleep(2) #Pause to switch to correct Screen
    
    while keyboard.is_pressed('q') == False: #run until q is pressed
        img = np.array(capture.getRaw())

        chopped_img = img[:, :, :3]# removes alpha
        y_img, x_img, RGB = np.shape(chopped_img)
        masked_img = np.zeros(shape=(y_img, x_img))
        start = time.time()
        #(A==B).all()
        for x in range(0, x_img):
            for y in range(0, y_img):
                img = chopped_img[y][x]
                if (img == [5, 154, 6]).all() or (img == [154, 101, 6]).all() or (img == [0, 142, 106]).all() or (img == [106, 149, 0]).all() or (img == [105, 90, 106]).all() or (img == [255, 96, 0]).all():
                    masked_img[y][x] = 1
        end = time.time()
        print(f'Elapsed: {end - start:.2f} seconds')
        cv2.imshow('final masked', masked_img)



        # # if = 
        # condlist = [img == [5, 154, 6, 255], img == [154, 101, 6, 255], img == [0, 142, 106, 255], img == [106, 149, 0, 255], img == [105, 90, 106, 255], img == [255, 96, 0, 255]]
        # #choice list has to match size condlist
        # choicelist = [1, 1, 1, 1, 1, 1]
        # #could be faster method but this seems decent enough
        # final_img = np.select(condlist, choicelist, 0) # so like basically i could have written this as a for x for y if = then 1 else 0. but this is probably faster and it's done 
        

        while keyboard.is_pressed('0') == False: #run until q is pressed
            time.sleep(.1)
        cv2.destroyAllWindows()
        time.sleep(.5)

def improved_ghost_filter():#if given full screen takes .16 seconds so crop image given
    #Use filter and have hsv range and do this for normal and both potential overlay's to get 1/0 mask then bitwise or the matrixs to get final matrix which just needs to be processed to find actual pos and center (:
    target_Window = {"top": 0, "left": 0, "width": 1920, "height": 1080}
    capture = WindowCapture(target_Window)
    vision = ComputerVision(target_Window, capture)

    time.sleep(2) #Pause to switch to correct Screen
    
    uncroppedImg = capture.getRaw()
    img = uncroppedImg[200:-200, 10:-10]


    #Best way I could find to do this takes .11-.12 seconds 
    wGhost = [6, 154, 5, 255] 
    lGhost = [6, 101, 154, 255] 
    bWGhost = [106, 142, 0, 255] 
    rWGhost = [0, 149, 106, 255] 
    bLGhost = [106, 90, 105, 255] 
    rLGhost = [0, 96, 255, 255]
    start = time.perf_counter_ns()
    result = np.all(img == wGhost, axis=-1) | np.all(img == lGhost, axis=-1) | np.all(img == bWGhost, axis=-1) | np.all(img == rWGhost, axis=-1) | np.all(img == bLGhost, axis=-1) | np.all(img == rLGhost, axis=-1)
    end = time.perf_counter_ns()
    ns_duration = end - start
    print(f"Converted ns: {ns_duration / 1e9:.9f} sec")

    sum_lor = np.sum(result.astype(np.int32))
    print(f"sum_lor {sum_lor}")



    y_img, x_img, RGBA = np.shape(img)
    masked_img = np.zeros(shape=(y_img, x_img, RGBA))
    for x in range(0, x_img):
        for y in range(0, y_img):
            if result[y][x]:
                masked_img[y][x] = [255, 255, 255, 255]           
    cv2.imshow('final masked', masked_img)
    cv2.waitKey()
    cv2.destroyAllWindows()
    
    # cv2.imshow('m', img)
    # cv2.waitKey()
    # cv2.destroyAllWindows()
    
    time.sleep(5)

def minMaxXY(a): #Given Bool Array a returns minX, maxX, minY, maxY
    # a = [[0, 3], [2, 4], [1, 5]]
    # a = [[False, False, False, False], [False, False, True, False], [False, True, True, False]]
    minXAxis, maxXAxis = np.minmax(a, 0)
    minYAxis, maxYAxis = np.minmax(a, 1)
    try:
        minX, maxX = np.nonzero(maxXAxis)[0][[0, -1]] # returns array of indexes,   [0] turning them into just indexes then [0,-1] returning first and last
        minY, maxY = np.nonzero(maxYAxis)[0][[0, -1]] # returns array of indexes,   [0] turning them into just indexes then [0,-1] returning first and last
    except:
        raise Exception("minmax found 0 True values")
    print("Max0", maxXAxis)
    print("Max1", maxYAxis)
    return minX, maxX, minY, maxY

def oldGetCurrentPos(self, raw_frame, buffer): #Given raw_frame returns minXB, minYB, minXR, minYR
    leftBlueCenter = [105, 0, 254, 255]
    rightRedCenter = [255, 0, 104, 255]
    leftBlueMask = np.all(raw_frame == leftBlueCenter, axis=-1)
    rightRedMask = np.all(raw_frame == rightRedCenter, axis=-1)
    leftFound = False
    rightFound = False
    try:
        minXB, maxXB, minYB, maxYB = self.minMaxXY(leftBlueMask, buffer)
        minXB += 6 
        minYB += 6
        leftFound = True
    except Exception as e:
        
        pass # failed to find
    try:
        minXR, maxXR, minYR, maxYR = self.minMaxXY(rightRedMask, buffer)
        minXR += 6 
        minYR += 6 
        rightFound = True
    except Exception as e:
        pass # failed to find
    if not(leftFound or rightFound):
        pass
        # change this if using
    
    self.leftDefaultPos[0] = minXB
    self.leftDefaultPos[1] = minYB
    self.rightDefaultPos[0] = minXR
    self.rightDefaultPos[1] = minYR
    return minXB, minYB, minXR, minYR 

if __name__ == "__main__":
    
    running_loop()
    # testing_screenshot()
    # test_ghost_filter()
    # improved_ghost_filter()

