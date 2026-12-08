import numpy as np
import PyQt5

from ZHI import ZurichInstruments
from Smaract_stage import Stage

class DualDemodulatorGHOST():
    '''
    Class for the acquisition of a GHOST trace with two demodulators in the same mode.
    '''

    started = PyQt5.QtCore.pyqtSignal() # Signal to indicate that the acquisition has started
    finished = PyQt5.QtCore.pyqtSignal() # Signal to indicate that the acquisition
    step = PyQt5.QtCore.pyqtSignal(int) 
    progress = PyQt5.QtCore.pyqtSignal(float)

    def __init__(self,step_size, step_num, demod_mode, averages):
        self.lockin = ZurichInstruments() # Create an instance of the Zurich Instruments class
        self.stage = Stage() # Create an instance of the SmarAct stage class 

        #Create instances of variables needed to run the GHOST loop
        self.step_size = step_size
        self.step_num = step_num
        self.demod_mode = demod_mode
        self.averages = averages

        self.running = False # Set running flag to false
        self.started.emit() # Emit the started signal

    def run(self):
        '''
        Run the GHOST acquisition loop. 
        '''
        self.running = True
        current_step = 0
        demod1data = np.zeros((2,self.step_num)) # An arrray to store the time delay from the stage and voltage from demodulator 1
        demod2data = np.zeros((2,self.step_num)) # An array to store the time delay from the stage and voltage from demodulator 2
        while self.running: # Only run the loop if running flag is True.
            while current_step < self.step_num: # Only run the loop if current step index is less than total steps
                data = self.lockin.get_dual_demod_data()
                if self.demod_mode == "X":
                    demod1 = data[0]
                    demod2 = data[4]
                elif self.demod_mode == "Y":
                    demod1 = data[1]
                    demod2 = data[5]
                elif self.demod_mode == "R":
                    demod1 = data[2]
                    demod2 = data[6]
                elif self.demod_mode == "θ":
                    demod1 = data[3]
                    demod2 = data[7]
                else:
                    raise ValueError("Invalid demodulator mode passed into the Dual Demodulator GHOST worker.")
                time = self.stage.getPosition() * (2 * 1e-12/2.9979458e8) # Convert the position to time given that the position is in pm and light travels the displacement twice.
                demod1data[:,current_step]=[time,demod1]
                demod2data[:,current_step]=[time,demod2]
                progress = (current_step+1)/self.step_num
                self.step.emit(current_step)
                self.progress.emit(progress)
                current_step+=1

            print("GHOST acquisition complete")
            self.running = False #Stop the acquisition

        self.finished.emit()

    def stop(self):
        '''
        Stop the acquisition by setting the running flag to false.
        '''
        self.running = False
                
