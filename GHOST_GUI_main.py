import numpy as np

import PyQt5

from GUI import Ui_MainWindow
from Smaract_stage import Stage, StageWorker
from ZHI import ZurichInstruments, ZHIWorker

class GHOST_GUI():
    def __init__(self):
        self.ui = Ui_MainWindow()
        self.stage = Stage()
        self.lockin = ZurichInstruments()

# ========================== STAGE FUNCTIONS ==========================

    def start_stage_worker(self):
        '''
        Start the SmarAct stage worker and set up a thread to receive constant position updates which will be displayed in GUI.
        '''
        self.stageThread = PyQt5.QtCore.QThread() # Variable to hold the stage thread
        self.stageWorker = StageWorker(self.stage) # Variable to hold the stage worker
        self.stageWorker.moveToThread(self.stageThread) # Put the worker on the thread

        # Connect the signals from the worker to the GUI functions
        self.stageThread.started.connect(self.stageWorker.run)
        self.stageWorker.finished.connect(self.stageThread.quit)
        self.stageWorker.finished.connect(self.stageWorker.deleteLater)
        self.stageThread.finished.connect(self.stageThread.deleteLater)
        self.stageWorker.newpos.connect(self.update_stage_position)

        self.stageThread.start() # Start the thread

    def connect_sensor(self):
        '''
        Connect to the SmarAct stage. This function sets the default velocity of the stage of 500um/s and selects the stage connected to the first port.
        '''
        self.stage.connectSensor()

    def connect_stage(self, channel):
        '''
        Connect to a specified stage. This function sets the default velocity of the stage of 500um/s.
        '''
        self.stage.connectStage(channel)

    def disconnect_stage(self):
        '''
        Disconnect the SmarAct stage and sensor.
        '''
        self.stage.disconnectStage()

    def get_stage_position(self):
        '''
        Returns the current position of the connected SmarAct stage positioner. Output is in micrometers.
        '''
        return self.stage.getPosition()*1e6

    def move_stage(self, value):
        '''
        Move the connected SmarAct stage to the input position. Value is taken in pm and converted to μm.
        '''
        self.stage.setPosition(int(value*1e6))

    def step_stage(self, value):
        '''
        Move the connected SmarAct stage by the input value. Input is in μm and converted to pm.
        '''
        self.stage.stepMove(int(value*1e6))

    def update_stage_position(self,pos):
        '''
        Update the stage position in the GUI. This function is called by the stage worker thread.
        '''
        self.ui.stage_pos.setValue(pos*1e-6) #Display the position in μm.

    def update_stage_velocity(self,value):
        '''
        Update the velocity of the connected SmarAct stage. Input is in μ/s and converted to pm/s. Then update the GUI.
        '''
        self.stage.setVelocity(int(value*1e6))
        self.ui.stage_veldisp.setValue(value) #Display the velocity in μm/s.

    # ======================== LOCK-IN FUNCTIONS =========================

    def start_lockin_worker(self):
        '''
        Start the Zurich Instruments lock-in worker and set up a thread to receive the demodulator updates continuously.
        '''

        self.lockinThread = PyQt5.QtCore.QThread() 
        self.lockinWorker = ZHIWorker(self.lockin)
        self.lockinWorker.moveToThread(self.lockinThread)

        self.lockinThread.started.connect(self.lockinWorker.run_freq_monitor) # Monitor the demodulator frequencies by default
        self.lockinWorker.finished.connect(self.lockinThread.quit)
        self.lockinWorker.finished.connect(self.lockinWorker.deleteLater)
        self.lockinThread.finished.connect(self.lockinThread.deleteLater)
        self.lockinWorker.demod_freqs.connect(self.update_demod_frequencies)

        self.lockinThread.start() # Start the lock-in thread.

    def update_demod_frequencies(self, freqs):
        '''
        Update the demodulator frequencies in the GUI.
        '''
        self.ui.lockin_triggerfreq.setValue(freqs[0])
        self.ui.lockin_demod1freq.setValue(freqs[1])
        self.ui.lockin_demod2freq.setValue(freqs[2])