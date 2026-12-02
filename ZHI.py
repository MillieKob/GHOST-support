from zhinst.toolkit import Session
import numpy as np
import PyQt5
import time

class ZurichInstruments:
    def __init__(self):
        self.session = Session('192.168.178.170', 8004) #Set up the IP and port of the Zurich Instruments device
        self.connect_lockin()

    def connect_lockin(self):
        '''
        Connect to the Zurich Instruments lock-in amplifier and set up the demodulators and boxcars for GHOST and differential measurements.

        This measurement assumes that one of the demodulators runs at half of the trigger frequency and the other at a quarter.
        '''
        self.device = self.session.connect_device("dev32434")
        
        #Laser rep rate trigger for boxcars
        self.session.devices['dev32434'].demods[0].adcselect(2) #Select trigger 1 as the input of demod1
        self.session.devices['dev32434'].demods[0].oscselect(0) #Select the first oscillator for demod1
        self.session.devices['dev32434'].extrefs[0].demodselect(0) #Select externalref1 as osc1
        self.session.devices['dev32434'].extrefs[0].enable(1)
        self.session.devices['dev32434'].demods[0].harmonic(1) #Do not divide the input frequency

        #Oscillator 2 acts as a reference for the measurement demodulators. It is divided by the lowest common multiple of the subharmonics of both of the demodulators. This is because a demodulator frequency can only be scaled by an integer multiple of the oscillator frequency.
        self.session.devices['dev32434'].demods[3].adcselect(2) #Select trigger 1 as the input of demod4
        self.session.devices['dev32434'].demods[3].oscselect(1) #Select the second oscillator for demod4
        self.session.devices['dev32434'].extrefs[1].demodselect(3) #Select extref2 as osc2
        self.session.devices['dev32434'].extrefs[1].enable(1)
        self.session.devices['dev32434'].demods[3].harmonic(12) #Divide laser signal used as trigger input by 12
        
        #Boxcars initial settings
        self.session.devices['dev32434'].boxcars[0].enable(1) #enable boxcars
        self.session.devices['dev32434'].boxcars[0].periods(1) #don't average the boxcar
        self.session.devices['dev32434'].boxcars[0].oscselect(0) #trigger boxcar with the first oscillator
        self.session.devices['dev32434'].boxcars[0].inputselect(0) #select voltage as the boxcars input
        self.session.devices['dev32434'].auxouts[0].outputselect(6) #send boxcars output into aux 1
        
        #GHOST demodulator
        self.session.devices['dev32434'].demods[1].adcselect(4) #Select aux1 as the input to demod2
        self.session.devices['dev32434'].demods[1].oscselect(1) #Trigger with oscillator 2
        self.session.devices['dev32434'].demods[1].harmonic(3) #Multiply the oscillator frequency by 3
        self.session.devices['dev32434'].demods[1].rate(40000)
        
        
        #DIFF demodulator
        self.session.devices['dev32434'].demods[2].adcselect(4) #Select aux1 as the input to demod3
        self.session.devices['dev32434'].demods[2].oscselect(1) #Trigger with oscillator 2
        self.session.devices['dev32434'].demods[2].harmonic(2) #multiply the oscillator frequency by 2
        self.session.devices['dev32434'].demods[2].rate(40000)

    def disconnect_lockin(self):
        '''
        Unsubscribe from the demodulator nodes and disconnect from the Zurich Instruments lock-in amplifier.
        '''
        self.device.demods[1].sample.unsubscribe()
        self.device.demods[2].sample.unsubscribe()
        self.session.disconnect_device("DEV32434")
        
    def set_boxcar_start(self,start_phase):
        '''
        Set the beginning of the boxcar window to a specific time after the trigger. This is measured in degrees where 360 is the full trigger period. Requires an input phase from the user between 0 and 360.
        '''
        self.session.devices['dev32434'].boxcars[0].windowstart(start_phase)
    
    def set_boxcar_width(self,width):
        '''
        Set the width of the boxcar window in seconds (I think, check this). Requires an input from the user.
        '''
        self.session.devices['dev32434'].boxcars[0].windowsize(width)
        
    def set_lockin_phase(self,demod,phase):
        '''
        Set the phase of a specific demodulator. Requires the demodulator index and the desired phase in degrees.
        '''
        self.session.devices['dev32434'].demods[demod].phaseshift(phase)

    def set_demodulator_harmonic(self,n1,d1,n2,d2):
        '''
        Set the frequency of a the measurement demodulators to n/d times the frequency of the reference signal. n and d are integers. Both demodulators are set simultaneously since a change in one requires a change in oscillator frequency.
        '''
        if n1 is not int or d1 is not int or n2 is not int or d2 is not int:
            raise TypeError("n and d must be integers for both demodulators")

        osc_freq = np.lcm(d1,d2) #Calculate the lowest common multiple of the demodulator harmonics.
        self.session.devices['dev32434'].demods[3].harmonic(osc_freq) #Set the demodulator frequency that references the oscillator to the lowest common multiple
        self.session.devices['dev32434'].demods[1].harmonic(n1*osc_freq/d1) #Set the frequency of the first measurement demodulator
        self.session.devices['dev32434'].demods[2].harmonic(n2*osc_freq/d2) #Set the frequency of hte second measurement demodulator
        #Note: Because osc_freq is a lowest common multiple of d1 and d2, this means that n*osc_freq/d will always be an integer provided n and d are integers. 
    
    def get_GHOST_data(self):
        '''
        Subscribe to the first demodulator, retrieve the x,y, and phase values, calculate r from x and y, then unsubscribe. Returns an array containing (x,y,r,phase).
        '''
        self.device.demods[1].sample.subscribe()
        data = self.session.poll(0.05) #Sets the duration over which data is collected.
        x = np.mean(data[self.device.demods[1].sample]['x']) #Average the x values over the duration of the poll
        y = np.mean(data[self.device.demods[1].sample]['y']) #Average the y values over the duration of the poll
        r = np.sqrt(x*x+y*y)
        phase = np.mean(data[self.device.demods[1].sample]['phase']) #Average the phase values over the duration of the poll
        self.device.demods[1].sample.unsubscribe()
        return (x,y,r,phase)
    
    def get_PP_data(self): 
        '''
        Subscribe to both the measurement demodulators, retrieve the x,y, and phase values for both, calculate r from x and y for both, then unsubscribe. Returns an array containing (x1,y1,r1,phase1,x2,y2,r2,phase2).
        '''
        self.device.demods[1].sample.subscribe()
        self.device.demods[2].sample.subscribe()
        data = self.session.poll(0.02) #Sets the duration over which data is collected.
        x1 = np.mean(data[self.device.demods[1].sample]['x']) #Average the x values over the duration of the poll
        y1 = np.mean(data[self.device.demods[1].sample]['y']) #Average the y values over the duration of the poll
        r1 = np.sqrt(x1*x1+y1*y1)
        phase1 = np.mean(data[self.device.demods[1].sample]['phase']) #Average the phase values over the duration of the poll
        x2 = np.mean(data[self.device.demods[2].sample]['x']) #Average the x values over the duration of the poll
        y2 = np.mean(data[self.device.demods[2].sample]['y']) #Average the y values over the duration of the poll
        r2 = np.sqrt(x2*x2+y2*y2)
        phase2 = np.mean(data[self.device.demods[2].sample]['phase']) #Average the phase values over the duration of the poll
        self.device.demods[1].sample.unsubscribe()
        self.device.demods[2].sample.unsubscribe()
        return (x1,y1,r1,phase1,x2,y2,r2,phase2)
    
    def DAQ_setup(self):
        '''
        Set up the Data Acquisition Module. Still WIP
        '''
        self.daq_module = self.session.modules.daq
        self.daq_module.device('dev32434')
        self.daq_module.type(0)
        self.daq_module.grid.cols(256)
        self.daq_module.holdoff.time(0.001)
        self.daq_module.subscribe(self.device.demods[1].sample.x)
        self.daq_module.triggernode('/dev32434/demods/1/sample.TrigIn1')
        
    def DAQ_run(self):
        '''
        Run the Data Acquisition Module. Still WIP
        '''
        self.daq_module.execute()
        while not self.daq_module.raw_module.finished():
            pass
        result = self.daq_module.read(raw=False, clk_rate=self.device.clockbase())
        data = np.mean((result[self.device.demods[1].sample.x][0].value[0]))
        self.daq_module.clearhistory(1)
        return data

class ZHIWorker(PyQt5.QtCore.QObject):
    '''
    Worker class for the Zurich Instruments lock-in amplifier. Use for continuous monitoring of demodulator frequencies, can also be enabled for continuous transission of demodulator outputs.
    '''

    started = PyQt5.QtCore.pyqtSignal()
    finished = PyQt5.QtCore.pyqtSignal()
    demod_freqs = PyQt5.QtCore.pyqtsignal(float,float,float)
    demod1_data = PyQt5.QtCore.pyqtsignal(float,float,float,float)
    demod2_data = PyQt5.QtCore.pyqtsignal(float,float,float,float)

    def __init__(self, lockin):
        '''
        Initialise the worker by connecting it to the lock-in class and setting the running flag to false. Emit a started signal.
        '''
        self.lockin = lockin
        self.running_freq = False
        self.running_data = False
        self.started.emit()

    def run_freq_monitor(self):
        '''
        Monitor the frequencies of the demodulators and emit signals. 
        '''
        self.running_freq = True
        while self.running_freq:
            freqs = [0,0,0] # Set up the array to hold the demodulator frequencies
            freqs[0] = self.lockin.session.devices['dev32434'].demods[0].frequency()
            freqs[1] = self.lockin.session.devices['dev32434'].demods[1].frequency()
            freqs[2] = self.lockin.session.devices['dev32434'].demods[2].frequency()
            self.demod_freqs.emit(freqs)
            time.sleep(1) # Adjust sleep time if needed

    def run_data_monitor(self):
        '''
        Monitor the outputs of the measurement demodulators and emit signals.
        '''
        self.running_data = True
        while self.running_data:
            data = self.lockin.get_PP_data() #Get the simultaneous measurement data
            self.demod1_data.emit(data[0],data[1],data[2],data[3]) #Emit the demodulator 1 data
            self.demod2_data.emit(data[4],data[5],data[6],data[7]) #Emit the demodulator 2 data
            time.sleep(0.2) # Adjust sleep time if needed

    def stop(self):
        '''
        Stop both frequency and data monitoring and emit a finished signal.
        '''
        self.running_freq = False
        self.running_data = False
        self.finished.emit()
