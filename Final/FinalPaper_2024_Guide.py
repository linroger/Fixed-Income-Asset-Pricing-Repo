# %% Packages
import math
import pandas as pd
import numpy as np
import io
import plotly.graph_objects as go
from numpy import exp, arange, hstack, diff
from scipy.optimize import fmin
from NLLS_Func import NLLS, NLLS_Min
from scipy.interpolate import interp1d, PchipInterpolator




#%% TIPS: CURVE FITTING USING NELSON-SIEGEL (UP TO 20 YEARS)

# --- Step 1: Load TIPS Bond Summary Data ---
# Assumption: The CSV file has a header row and data begins immediately.
DataR_df = pd.read_csv('TIPS_01152013-Table.csv', header=0)
print("TIPS Data Columns:", DataR_df.columns.tolist())
# Adjust the following column names as needed based on the printed list.
# For example, assume the file has columns: ['ID', 'Bid', 'Ask', ...]
BidR = DataR_df['Bid'].to_numpy()
AskR = DataR_df['Ask'].to_numpy()
PriceR = (BidR + AskR) / 2

# --- Step 2: Load the Cash Flow and Maturity Matrices for TIPS ---
# The file is assumed to contain two matrices separated by a blank line.
with open('CF_Maturity_TIPS.csv', 'r') as f:
    lines = f.readlines()

# Identify the blank line that separates the two matrices.
split_index = next(i for i, line in enumerate(lines) if line.strip() == '')
# Ensure we only read rows that are nonblank.
cf_lines = [line for line in lines[:split_index] if line.strip() != '']
mat_lines = [line for line in lines[split_index+1:] if line.strip() != '']

# Read the matrices using StringIO (no headers assumed).
CashFlowR = pd.read_csv(io.StringIO(''.join(cf_lines)), header=None).to_numpy()
MatR = pd.read_csv(io.StringIO(''.join(mat_lines)), header=None).to_numpy()

# --- Step 3: Fit the Nelson–Siegel Model for TIPS ---
# Starting parameters: beta0 = 5%, beta1 = -1%, beta2 = 1%, lambda = 1.
vecR0 = np.array([5, -1, 1, 1]) / 100
vecR = fmin(func=NLLS_Min, x0=vecR0, args=(PriceR, MatR, CashFlowR), disp=False)

# Unpack the optimized parameters.
th0R, th1R, th2R, laR = vecR
# Compute fitted prices and the residual sum using NLLS.
J, PPhatR = NLLS(vecR, PriceR, MatR, CashFlowR)

# --- Step 4: Compute Yield Curve, Discount Factors, and Forward Rates (TIPS) ---
hs = 0.5
T = np.arange(hs, 30 + hs, hs)
YccR = th0R + th1R * ((1 - np.exp(-T / laR)) / (T / laR)) + th2R * (((1 - np.exp(-T / laR)) / (T / laR)) - np.exp(-T / laR))
ZZccR = np.exp(-YccR * T)
FWDR = np.diff(-np.log(ZZccR)) / np.diff(T)
FWDR = np.hstack((YccR[0], FWDR))

# --- Step 5: Plot TIPS Curves using Plotly ---
# Yield Curve
fig_yield_R = go.Figure()
fig_yield_R.add_trace(go.Scatter(x=T, y=YccR, mode='lines', name='TIPS Yield Curve'))
fig_yield_R.update_layout(title='TIPS Yield Curve',
                          xaxis_title='Maturity (Years)',
                          yaxis_title='Yield')
fig_yield_R.show()

# Forward Rate Curve
fig_forward_R = go.Figure()
fig_forward_R.add_trace(go.Scatter(x=T, y=FWDR, mode='lines', name='TIPS Forward Rates'))
fig_forward_R.update_layout(title='TIPS Forward Rate Curve',
                            xaxis_title='Maturity (Years)',
                            yaxis_title='Forward Rate')
fig_forward_R.show()


#%% NOMINAL RATES: CURVE FITTING USING NELSON-SIEGEL

# --- Step 1: Load Nominal (Treasury) Bond Summary Data ---
DataN_df = pd.read_csv('Treasuries_01152013-Table.csv', header=0)
print("Treasuries Data Columns:", DataN_df.columns.tolist())
# Adjust the following column names as needed.
# For example, assume the file has columns: ['ID', 'Bid', 'Ask', 'Clean Price', 'Accrued Interest', ...]
Bid = DataN_df['Bid'].to_numpy()
Ask = DataN_df['Ask'].to_numpy()
CleanPrice = (Bid + Ask) / 2
AccrInt = DataN_df['Accrued Interest'].to_numpy() / 2
PriceN = CleanPrice + AccrInt

# --- Step 2: Load the Cash Flow and Maturity Matrices for Nominal Bonds ---
with open('CFMatrixTreasuries.csv', 'r') as f:
    lines = f.readlines()
split_index = next(i for i, line in enumerate(lines) if line.strip() == '')
cf_lines = [line for line in lines[:split_index] if line.strip() != '']
mat_lines = [line for line in lines[split_index+1:] if line.strip() != '']

CashFlowN = pd.read_csv(io.StringIO(''.join(cf_lines)), header=None).to_numpy()
MatN = pd.read_csv(io.StringIO(''.join(mat_lines)), header=None).to_numpy()

# --- Step 3: Fit the Nelson–Siegel Model for Nominal Rates ---
vec0 = np.array([5, -1, 1, 1]) / 100
vec = fmin(func=NLLS_Min, x0=vec0, args=(PriceN, MatN, CashFlowN), disp=False)

th0, th1, th2, la = vec
J, PPhat = NLLS(vec, PriceN, MatN, CashFlowN)

# --- Step 4: Compute Yield Curve, Discount Factors, and Forward Rates (Nominal) ---
YccN = th0 + th1 * ((1 - np.exp(-T / la)) / (T / la)) + th2 * (((1 - np.exp(-T / la)) / (T / la)) - np.exp(-T / la))
ZZccN = np.exp(-YccN * T)
FWDN = np.diff(-np.log(ZZccN)) / np.diff(T)
FWDN = np.hstack((YccN[0], FWDN))

# --- Step 5: Plot Nominal Curves using Plotly ---
# Yield Curve
fig_yield_N = go.Figure()
fig_yield_N.add_trace(go.Scatter(x=T, y=YccN, mode='lines', name='Nominal Yield Curve'))
fig_yield_N.update_layout(title='Nominal Yield Curve',
                          xaxis_title='Maturity (Years)',
                          yaxis_title='Yield')
fig_yield_N.show()

# Forward Rate Curve
fig_forward_N = go.Figure()
fig_forward_N.add_trace(go.Scatter(x=T, y=FWDN, mode='lines', name='Nominal Forward Rates'))
fig_forward_N.update_layout(title='Nominal Forward Rate Curve',
                            xaxis_title='Maturity (Years)',
                            yaxis_title='Forward Rate')
fig_forward_N.show()

#%% PCA QUESTION
if part2==1:
    
    # load time series data
    # real data
    dataR = array(pd.read_excel('DataFinal2024.xlsx',sheet_name='RealRates_Monthly',skiprows=4,usecols=arange(2,20)))
    MatR = arange(1,20)
    yieldsR = dataR[:,:]
    TR,MR = yieldsR.shape
    
    
    # nominal data
    dataR = array(pd.read_excel('DataFinal2024.xlsx',sheet_name='NominalRates_Monthly',skiprows=4,usecols=arange(2,21)))
    Mat = arange(0,20)
    yields = data[:,:]
    T,M = yields.shape
   
   
    # Insert the data for PCA (note: You have to choose what data, including
    # whether in first difference or not).
    DataPCA = ???
    Tp,Mp = DataPCA.shape
    
    SIGMA = cov(DataPCA,rowvar=False,ddof=1)
    E, V  = eigh(SIGMA)

    #%% component 1
    z1  = DataPCA@V[:,-1]
    z11 = vstack((ones(Tp-1),z1)).T
    b1  = inv(z11.T@z11)@z11.T@DataPCA             # first component
    e1  = DataPCA - z11@b1                         # residuals

    TSS   = diag(DataPCA.T@DataPCA)                     # Total sum squares
    RSS1  = diag(e1.T@e1)                     # Residual sum of squares
    sisq1 = (RSS1/(Tp-3)).reshape((Mp,1))
    t1    = b1/(sqrt(diag(inv(z11.T@z11)).reshape((2,1))@sisq1.T))
    R2_1  = 1-RSS1/TSS

    #%% component 2
    z2  = e1@V[:,-2]
    z22 = vstack((ones(Tp-1),z1,z2)).T
    b2  = inv(z22.T@z22)@z22.T@DataPCA            # second component
    e2 = DataPCA - z22@b2                         # residuals

    RSS2  = diag(e2.T@e2)                    # Residual sum of squares
    sisq2 = (RSS2/(Tp-3)).reshape((Mp,1))
    t2    = b2/(sqrt(diag(inv(z22.T@z22)).reshape((3,1))@sisq2.T))
    R2_2  = 1-RSS2/TSS
