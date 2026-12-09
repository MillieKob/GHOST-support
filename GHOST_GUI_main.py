import numpy as np

import PyQt5
import pyqtgraph as pg

from GUI import Ui_MainWindow
from Smaract_stage import Stage, StageWorker
from ZHI import ZurichInstruments, ZHIWorker
from GHOST_worker import DualDemodulatorGHOST

class GHOST_GUI():
    def __init__(self):
        self.ui = Ui_MainWindow()
        self.stage = Stage()
        self.lockin = ZurichInstruments()
        self.dual_demod_GHOST = DualDemodulatorGHOST

        #Connect the GUI buttons to the functions
        self.ui.zhi_updateboxcars.clicked.connect(self.update_boxcars)
        self.ui.zhi_startcontacq.clicked.connect(self.start_lockin_continuous_acquisition)
        self.ui.zhi_stopcontacq.clicked.connect(self.stop_lockin_continuous_acquisition)

        # Set up the display widgets
        pen = PyQt5.QtGui.QColor(1,113,113) # Set the colour of the plot

        demod1_widget = self.ui.demod1plot # Variable to hold the first demodulator plot widget
        demod1_item = demod1_widget.PyQt5.QtWidgets.getPlotItem()
        demod1_item.setLabel('left', 'Voltage')
        demod1_item.setLabel('bottom', 'Time')
        demod1_widget.setBackground(249,249,249) # Set the background colour to an off-white.

        self.demod1_curve = pg.PlotCurveItem(pen=pen) #A variable that stores the first demodulator data.
        demod1_item.addItem(self.demod1_curve)

        demod2_widget = self.ui.demod2plot # Variable to hold the second demodulator plot widget
        demod2_item = demod2_widget.PyQt5.QtWidgets.getPlotItem()
        demod2_item.setLabel('left', 'Voltage')
        demod2_item.setLabel('bottom', 'Time')
        demod2_widget.setBackground(249,249,249) # Set the background colour to an off-white.

        self.demod2_curve = pg.PlotCurveItem(pen=pen) #A variable that stores the second demodulator data.
        demod2_item.addItem(self.demod2_curve)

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

        #Ensure the worker starts and when finished the thread is stopped and deleted.
        self.lockinThread.started.connect(self.lockinWorker.run)
        self.lockinWorker.finished.connect(self.lockinThread.quit)
        self.lockinWorker.finished.connect(self.lockinWorker.deleteLater)
        self.lockinThread.finished.connect(self.lockinThread.deleteLater)

        # Connect the signals from the worker to the GUI class functions
        self.lockinWorker.demod_freqs.connect(self.update_demod_frequencies) #Update the frequencies whenever the signal is emmited
        self.lockinWorker.demod_data.connect(self.update_continuous_demod_data) #Update the demodulator data whenever the signal is emmited

        self.lockinThread.start() # Start the lock-in thread.

    def update_demod_frequencies(self, freqs):
        '''
        Update the demodulator frequencies in the GUI.
        '''
        self.ui.lockin_triggerfreq.setValue(freqs[0]) # Demodulator which triggers the boxcars
        self.ui.lockin_demod1freq.setValue(freqs[1]) # The first measurement demodulator
        self.ui.lockin_demod2freq.setValue(freqs[2]) # The second measurement demodulator

    def update_boxcars(self);
        '''
        Grab the input values from the GUI and then set the boxcar integrator.
        '''
        start = self.ui.zhi_boxcarsstart.value()
        width = self.ui.zhi_boxcarssize.value()
        self.lockin.set_boxcar_start(start)
        self.lockin.set_boxcar_width(width*1e-6) #Convert to seconds

    def start_lockin_continuous_acquisition(self):
        '''
        Start the continuous acquisition of demodulator data. This function is called by the start button in the GUI.
        '''
        self.lockinWorker.start_data_monitor()
        self.demod1_curve.setData(np.linspace(0,1,500),np.zeros(500)) # Reset demodulator 1 plot. Time axis is normalised and up to 500 data points will be stored
        self.demod2_curve.setData(np.linspace(0,1,500),np.zeros(500)) # Reset demodulator 2 plot. Time axis is normalised and up to 500 data points will be stored

    def stop_lockin_continuous_acquisition(self):
        '''
        Stop the continuous acquisition of demodulator data. This function is called by the stop button in the GUI.
        '''
        self.lockinWorker.stop_data_monitor()

    def update_continuous_demod_data(self, demod_data):
        '''
        Update the demodulator data in the GUI. In case of continuous acquisition, this function is called by the lock-in worker.
        '''
        self.demod1_curve.setData(np.linspace(0,1,500),np.roll(self.demod1_curve.getData()[1],1)) # Shift the data to the right by 1
        self.demod2_curve.setData(np.linspace(0,1,500),np.roll(self.demod2_curve.getData()[1],1)) # Shift the data to the right by 1

        if self.ui.zhi_demod1mode.currentText() == "X":
            demod1data = demod_data[0]
        elif self.ui.zhi_demod1mode.currentText() == "Y":
            demod1data = demod_data[1]
        elif self.ui.zhi_demod1mode.currentText() == "R":
            demod1data = demod_data[2]
        elif self.ui.zhi_demod1mode.currentText() == "θ":
            demod1data = demod_data[3]
        else:
            raise ValueError("Invalid demodulator 1 mode selected.")

        if self.ui.zhi_demod2mode.currentText() == "X":
            demod2data = demod_data[4]
        elif self.ui.zhi_demod2mode.currentText() == "Y":
            demod2data = demod_data[5]
        elif self.ui.zhi_demod2mode.currentText() == "R":
            demod2data = demod_data[6]
        elif self.ui.zhi_demod2mode.currentText() == "θ":
            demod2data = demod_data[7]    
        else:
            raise ValueError("Invalid demodulator 2 mode selected.")

        self.demod1_curve.setData(np.linspace(0,1,500),np.append(self.demod1_curve.getData()[1][1:],demod1data)) # Add the new data point as the first array element
        self.demod2_curve.setData(np.linspace(0,1,500),np.append(self.demod2_curve.getData()[1][1:],demod2data)) # Add the new data point as the first array element 

    # ======================== GHOST FUNCTIONS ========================

    def start_dual_demod_GHOST(self):
        '''
        Begin the acquisition of a GHOST trace using two demodulators simultaneously. 
        '''
        self.stop_lockin_continuous_acquisition() #Stop the continuous acquisiton
        self.demod1_curve.setData(np.linspace(0,1,500),np.zeros(500)) # Reset demodulator 1 plot. Time axis is normalised and up to 500 data points will be stored
        self.demod2_curve.setData(np.linspace(0,1,500),np.zeros(500)) # Reset demodulator 2 plot. Time axis is normalised and up to 500 data points will be stored

        #Grab the inputs from the GUI
        step_size = self.ui.zhi_dualdemodGHOSTstepsize.currentText()
        step_num = self.ui.zhi_dualdemodGHOSTstepnp.currentText()
        demod_mode = self.ui.zhi_dualdemodGHOSTmode.currentValue()
        averages = self.ui.zhi_dualdemodGHOSTavg.currentText()

        self.ghostThread = PyQt5.QtCore.QThead()
        self.ghostWorker = DualDemodulatorGHOST(step_size,step_num,demod_mode,averages)
        self.ghostWorker.moveToThread(self.ghostThread)

        self.ghostThread.started.connect(self.ghostWorker.run)
        self.ghostWorker.finished.connect(self.ghostThread.quit)
        self.ghostWorker.finished.connect(self.ghostWorker.deleteLater)
        self.ghostThread.finished.connect(self.ghostThread.deleteLater)

        self.ghostWorker.step.connect(self.update_dual_demod_GHOST) # Update the display

        self.ghostThread.start()

    def update_dual_demod_GHOST(self):
        '''
        Update the display for the dual demodulation measurement, called by the signal from the GHOST worker
        '''