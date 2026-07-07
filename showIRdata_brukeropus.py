import wx
from brukeropus import read_opus  # OPUS file reader: https://github.com/joshduran/brukeropus
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

### my definintions ###


def _param(params, *keys, default=None):
    """Return the first present parameter value (handles e.g. NSS vs NSR)."""
    for k in keys:
        if k in params.keys():
            return getattr(params, k)
    return default


def readANDplotIRdata(filepath):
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

    print('Measurement parameters:')
    print(f'    Resolution = {resolution} cm-1')
    print(f'    J-stop = {Jstop}')
    print(f'    Mirror speed = {mspeed} kHz')
    print(f'    Ref. scans/Sample scans = {RefScans}/{SampleScans}')
    print(f'    Sample Spectrum duration = {m_time} s')
    print(f'    1 sample scan time = {m_time_scan} s')
    print(f'    Aquisition mode = {mode}')
    print(f'')

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ab_x,
        y=ab_data,
        mode='lines',
        name='spectrum 1',  # this sets its legend entry
        line=dict(color='firebrick', width=1)     # 'rgb(150,150,150)'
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
