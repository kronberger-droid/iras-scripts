import wx
from brukeropus import read_opus  # OPUS file reader: https://github.com/joshduran/brukeropus
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import math

### my definintions ###

# === RMS noise limits ===
# range 1
wn_l1=1900
wn_h1=2100
# range 2
wn_l2=1900 #1320
wn_h2=2100 # 1420

#==========================


def _param(params, *keys, default=None):
    """Return the first present parameter value (handles e.g. NSS vs NSR)."""
    for k in keys:
        if k in params.keys():
            return getattr(params, k)
    return default


# find the nearest neighbour of a value in an array
def find_nearest(array, value):
    array = np.asarray(array)
    idx = (np.abs(array - value)).argmin()
    return (idx,array[idx])

# calculate the RMS value
def RMS(actual, fit):
    mse = np.mean((actual - fit)**2) # mean square error
    rmse = np.sqrt(mse) # root mean square error
    return rmse

# function to fit
def func(x, a, b, c):
    return a*(x-b)**2 + c #parabolic fit

# calculate RMS noise in range of spectrum with applying a fit function
def calcSpectRMS(lower_limit,upper_limit,x,y):
    idx_low=find_nearest(x,lower_limit)[0]
    idx_high=find_nearest(x,upper_limit)[0]

    x = x[idx_low:idx_high]
    y = y[idx_low:idx_high]

    popt, pcov = curve_fit(func,x,y)
    y_fit = func(x, *popt)
    y_corr = y-y_fit # baseline corrected y

    RMSnoise = RMS(y,y_fit)
    return(RMSnoise,x,y_fit)

# read the IRAS data file
def readANDplotIRdata(filepath):
    print(filepath)
    opus = read_opus(filepath)        # legacy: OpusSpectrum(file_name)
    file_name_short = opus.name       # basename, cross-platform

    # Data objects. brukeropus builds the wavenumber axis (.x) and y-values (.y),
    # so the legacy manual axis construction (v_delta / np.delete / ab_x loop) is
    # no longer needed.
    reference_data = opus.rf          # single-channel reference (legacy: .scrf)
    sample_data = opus.sm             # single-channel sample    (legacy: .scsm)
    ab = opus.a                       # absorbance               (legacy: .ab)

    # Measurement parameters (3-char OPUS keys, lower-case in brukeropus)
    Jstop = opus.params.apt           # J-stop / aperture setting in mm
    mspeed = opus.params.vel          # mirror velocity in kHz
    RefScans = _param(opus.rf_params, 'nss', 'nsr')   # number of reference scans
    SampleScans = opus.params.nss     # number of sample scans
    resolution = opus.params.res      # resolution of measurement
    mode = opus.params.plf            # type of measurement (transmission, reflectance)...
    m_time = opus.params.dur          # measurement time in s
    m_time_scan = m_time / SampleScans

    # Absorbance: x already aligned to y (npt points). Keep the legacy -1 offset
    # that converts the ratio spectrum to delta-R/R0.
    ab_x = ab.x                       # wavenumber axis (use ab.wn to force cm-1)
    ab_data = ab.y - 1

    # calculation of the RMS noise in the different regions
    #for the limit of the range see on top
    RMSnoise1 = calcSpectRMS(wn_h1,wn_l1,ab_x,ab_data)[0]
    x_noise1 = calcSpectRMS(wn_h1,wn_l1,ab_x,ab_data)[1]
    y_noise1 = calcSpectRMS(wn_h1,wn_l1,ab_x,ab_data)[2]
    #for the limit of the range see on top
    RMSnoise2 = calcSpectRMS(wn_h2,wn_l2,ab_x,ab_data)[0]
    x_noise2 = calcSpectRMS(wn_h2,wn_l2,ab_x,ab_data)[1]
    y_noise2 = calcSpectRMS(wn_h2,wn_l2,ab_x,ab_data)[2]

    print('Measurement parameters:')
    print(f'      Resolution = {resolution} cm-1')
    print(f'      J-stop = {Jstop}')
    print(f'      Mirror speed = {mspeed} kHz')
    print(f'      Ref. scans/Sample scans = {RefScans}/{SampleScans}')
    print(f'      Sample Spectrum duration = {m_time} s')
    print(f'      Time for 1 scans = {m_time_scan} s')
    print(f'      Aquisition mode = {mode}')
    print('Noise with parabolic fit:')
    print(f'      RMS noise ({wn_l1}-{wn_h1} cm-1) = {"{:e}".format(RMSnoise1)}')
    print(f'      RMS noise ({wn_l2}-{wn_h2} cm-1) = {"{:e}".format(RMSnoise2)}')
    print(f'')


    # plot spectrum
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ab_x,
        y=ab_data,
        mode='lines',
        name='spectrum 1',  # this sets its legend entry
        line=dict(color='firebrick', width=1)     # 'rgb(150,150,150)'
    ))
    fig.add_trace(go.Scatter(
        x=x_noise1,
        y=y_noise1,
        mode='lines',
        name='noise fit',  # this sets its legend entry
        line=dict(color='lightcoral', width=1)     # 'rgb(150,150,150)'
    ))
    fig.add_trace(go.Scatter(
        x=x_noise2,
        y=y_noise2,
        mode='lines',
        name='noise fit',  # this sets its legend entry
        line=dict(color='lightcoral', width=1)     # 'rgb(150,150,150)'
    ))
    fig['layout']['xaxis']['autorange'] = "reversed"
    fig.update_layout(
        title=file_name_short,
        plot_bgcolor='white',
        xaxis_title="wavenumber (cm<sup>-1</sup>)",
        yaxis_title="Δ<i>R</i>/<i>R</i><sub>0</sub> (arb. units.)",
        legend_title='legend title',
        font=dict(
            family="CMU Serif",#"CMU Serif", #"Calibri, monospace"
            size=18,
            color="Black"
        )
    )
    fig.update_layout(
        xaxis = dict(
            mirror=True,
            ticks='inside',
            showline=True,
            linecolor='black',
            gridcolor='lightgrey',
            zerolinecolor='lightgrey'
        ),
        yaxis = dict(
            showexponent = 'all',
            exponentformat = 'e',
            mirror=True,
            ticks='inside',
            showline=True,
            linecolor='black',
            gridcolor='lightgrey',
            zerolinecolor='lightgrey'
        )
    )
    fig.show()

########################################################################

########################################################################
class MyFileDropTarget(wx.FileDropTarget):
    """"""

    # ----------------------------------------------------------------------
    def __init__(self, window):
        """Constructor"""
        wx.FileDropTarget.__init__(self)
        self.window = window

    # ----------------------------------------------------------------------
    def OnDropFiles(self, x, y, filenames):
        """
        When files are dropped, write where they were dropped and then
        the file paths themselves
        """
        self.window.SetInsertionPointEnd()
        self.window.updateText("\n%d file(s) dropped at %d,%d:\n" %
                               (len(filenames), x, y))

# ==========================================================================================

        readANDplotIRdata(filenames[0])

# ==========================================================================================


        for filepath in filenames:
            self.window.updateText(filepath + '\n')
        return True

        ########################################################################


class DnDPanel(wx.Panel):
    """"""

    # ----------------------------------------------------------------------
    def __init__(self, parent):
        """Constructor"""
        wx.Panel.__init__(self, parent=parent)

        file_drop_target = MyFileDropTarget(self)
        lbl = wx.StaticText(self, label="Drag one file here:")
        self.fileTextCtrl = wx.TextCtrl(self,
                                        style=wx.TE_MULTILINE | wx.HSCROLL | wx.TE_READONLY)
        self.fileTextCtrl.SetDropTarget(file_drop_target)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(lbl, 0, wx.ALL, 5)
        sizer.Add(self.fileTextCtrl, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(sizer)

    # ----------------------------------------------------------------------
    def SetInsertionPointEnd(self):
        """
        Put insertion point at end of text control to prevent overwriting
        """
        self.fileTextCtrl.SetInsertionPointEnd()

    # ----------------------------------------------------------------------
    def updateText(self, text):
        """
        Write text to the text control
        """
        self.fileTextCtrl.WriteText(text)


########################################################################
class DnDFrame(wx.Frame):
    """"""

    # ----------------------------------------------------------------------
    def __init__(self):
        """Constructor"""
        wx.Frame.__init__(self, parent=None, title="Move one spectrum file here")
        panel = DnDPanel(self)
        self.Show()


# ----------------------------------------------------------------------
if __name__ == "__main__":
    app = wx.App(True)
    frame = DnDFrame()
    app.MainLoop()
