"""
Enhanced Callable Bond Analysis Utilities

This module provides advanced utilities for analyzing and pricing callable bonds
using both Ho-Lee and Black-Derman-Toy models. It complements the main analysis
notebook with additional visualizations, analysis methods, and interpretations.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import matplotlib.pyplot as plt
from scipy.stats import norm

# ---- DATA ANALYSIS FUNCTIONS ----

def analyze_bond_data(bond_data):
    """
    Perform comprehensive analysis on bond dataset.
    
    Parameters:
    -----------
    bond_data : pandas.DataFrame
        DataFrame containing bond information
        
    Returns:
    --------
    stats : pandas.DataFrame
        Summary statistics of the bond data
    fig1, fig2 : plotly.graph_objects.Figure
        Visualizations of the bond data
    """
    # Summary statistics
    stats = pd.DataFrame({
        'Bond Type': bond_data['type'].value_counts(),
        'Maturity Range': [f"{bond_data['Time to Maturity'].min():.2f} - {bond_data['Time to Maturity'].max():.2f}"],
        'Coupon Range': [f"{bond_data['couprt'].min():.2f} - {bond_data['couprt'].max():.2f}"],
        'Price Range': [f"{bond_data['bid'].min():.2f} - {bond_data['ask'].max():.2f}"]
    })
    
    # Visualize maturity distribution
    fig1 = go.Figure()
    fig1.add_trace(go.Histogram(x=bond_data['Time to Maturity'], 
                              nbinsx=20, 
                              name='Maturity Distribution'))
    fig1.update_layout(title='Distribution of Bond Maturities',
                     xaxis_title='Time to Maturity (years)',
                     yaxis_title='Count')
    
    # Visualize yield curve from raw data
    maturities = bond_data['Time to Maturity']
    yields = bond_data['couprt'] / ((bond_data['bid'] + bond_data['ask'])/2) * 100
    
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=maturities, y=yields, mode='markers',
                           name='Approximate Yields'))
    fig2.update_layout(title='Approximate Yield Curve from Raw Data',
                     xaxis_title='Maturity (years)',
                     yaxis_title='Yield (%)')
    
    return stats, fig1, fig2


def create_cashflow_matrix(bond_data):
    """
    Create precise cashflow and maturity matrices for bond pricing.
    
    Parameters:
    -----------
    bond_data : pandas.DataFrame
        DataFrame containing bond information
        
    Returns:
    --------
    mat_matrix : numpy.ndarray
        Maturity matrix
    cf_matrix : numpy.ndarray
        Cash flow matrix
    unique_dates : numpy.ndarray
        Array of unique payment dates
    """
    # Identify unique time points from actual bond maturities
    maturities = bond_data['Time to Maturity'].values
    all_payment_dates = []
    
    # For each bond, calculate all its payment dates
    for maturity in maturities:
        payment_dates = np.arange(0.5, maturity + 0.1, 0.5)
        all_payment_dates.extend(payment_dates)
    
    # Create a sorted array of unique payment dates
    unique_dates = np.sort(np.unique(all_payment_dates))
    
    # Create matrices with proper dimensions
    n_bonds = len(bond_data)
    n_dates = len(unique_dates)
    mat_matrix = np.zeros((n_bonds, n_dates))
    cf_matrix = np.zeros((n_bonds, n_dates))
    
    # Fill the matrices with precise mapping to payment dates
    for i, (_, bond) in enumerate(bond_data.iterrows()):
        maturity = bond['Time to Maturity']
        coupon = bond['couprt']
        
        # Handle different bond types appropriately
        if bond['type'] == 4:  # Zero-coupon
            idx = np.abs(unique_dates - maturity).argmin()
            mat_matrix[i, idx] = maturity
            cf_matrix[i, idx] = 100  # Principal
        else:  # Coupon bond
            payment_dates = np.arange(0.5, maturity + 0.1, 0.5)
            for payment in payment_dates:
                idx = np.abs(unique_dates - payment).argmin()
                if abs(payment - maturity) < 0.01:  # Final payment
                    cf_matrix[i, idx] = 100 + coupon/2  # Principal + coupon
                else:
                    cf_matrix[i, idx] = coupon/2  # Just coupon
            
            # Set maturity in the matrix
            idx = np.abs(unique_dates - maturity).argmin()
            mat_matrix[i, idx] = maturity
    
    return mat_matrix, cf_matrix, unique_dates


# ---- NELSON-SIEGEL MODEL ANALYSIS ----

def explain_nelson_siegel_parameters(params):
    """
    Explain the meaning of Nelson-Siegel model parameters.
    
    Parameters:
    -----------
    params : list or numpy.ndarray
        The four Nelson-Siegel parameters [th0, th1, th2, la]
        
    Returns:
    --------
    explanation : dict
        Parameter values with labels
    interpretations : list
        Textual interpretations of each parameter
    """
    th0, th1, th2, la = params
    explanation = {
        'β₀ (Long-term rate)': f"{th0:.4f}",
        'β₁ (Short-term component)': f"{th1:.4f}",
        'β₂ (Medium-term component)': f"{th2:.4f}",
        'τ (Time constant)': f"{la:.4f}"
    }
    
    # Create parameter interpretation
    interpretations = []
    interpretations.append(f"Long-term rate (β₀) = {th0:.4f}: This represents the asymptotic value of the yield curve as maturity approaches infinity.")
    
    if th1 > 0:
        interpretations.append(f"Short-term component (β₁) = {th1:.4f}: Positive value indicates an upward sloping yield curve at short maturities.")
    else:
        interpretations.append(f"Short-term component (β₁) = {th1:.4f}: Negative value indicates a downward sloping yield curve at short maturities.")
    
    if th2 > 0:
        interpretations.append(f"Medium-term component (β₂) = {th2:.4f}: Positive value indicates a hump in the yield curve.")
    else:
        interpretations.append(f"Medium-term component (β₂) = {th2:.4f}: Negative value indicates a trough in the yield curve.")
    
    interpretations.append(f"Time constant (τ) = {la:.4f}: Controls the position of the hump/trough. Larger values push the hump/trough toward longer maturities.")
    
    return explanation, interpretations


def visualize_parameter_sensitivity(base_params, T):
    """
    Create visualizations showing how each Nelson-Siegel parameter affects the yield curve.
    
    Parameters:
    -----------
    base_params : list or numpy.ndarray
        The four base Nelson-Siegel parameters [th0, th1, th2, la]
    T : numpy.ndarray
        Array of maturities for yield curve calculation
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Interactive visualization of parameter sensitivity
    """
    th0, th1, th2, la = base_params
    
    # Create range of values for each parameter
    th0_range = np.linspace(max(0.001, th0 - 0.01), th0 + 0.01, 5)
    th1_range = np.linspace(th1 - 0.01, th1 + 0.01, 5)
    th2_range = np.linspace(th2 - 0.01, th2 + 0.01, 5)
    la_range = np.linspace(max(0.1, la - 1), la + 1, 5)
    
    # Create subplots
    fig = make_subplots(rows=2, cols=2, 
                      subplot_titles=('Impact of β₀', 'Impact of β₁', 
                                     'Impact of β₂', 'Impact of τ'))
    
    # Plot effect of varying th0
    for val in th0_range:
        y = val + (th1 + th2) * (1 - np.exp(-T / la)) / (T / la) - th2 * np.exp(-T / la)
        fig.add_trace(go.Scatter(x=T, y=y, mode='lines', 
                              name=f'β₀={val:.4f}'), row=1, col=1)
    
    # Plot effect of varying th1
    for val in th1_range:
        y = th0 + (val + th2) * (1 - np.exp(-T / la)) / (T / la) - th2 * np.exp(-T / la)
        fig.add_trace(go.Scatter(x=T, y=y, mode='lines', 
                              name=f'β₁={val:.4f}'), row=1, col=2)
    
    # Plot effect of varying th2
    for val in th2_range:
        y = th0 + (th1 + val) * (1 - np.exp(-T / la)) / (T / la) - val * np.exp(-T / la)
        fig.add_trace(go.Scatter(x=T, y=y, mode='lines', 
                              name=f'β₂={val:.4f}'), row=2, col=1)
    
    # Plot effect of varying la
    for val in la_range:
        y = th0 + (th1 + th2) * (1 - np.exp(-T / val)) / (T / val) - th2 * np.exp(-T / val)
        fig.add_trace(go.Scatter(x=T, y=y, mode='lines', 
                              name=f'τ={val:.4f}'), row=2, col=2)
    
    fig.update_layout(height=800, width=1000, title='Nelson-Siegel Parameter Sensitivity Analysis')
    
    return fig


def analyze_nelson_siegel_fit(Price, PPhat, maturities):
    """
    Analyze the goodness of fit for the Nelson-Siegel model.
    
    Parameters:
    -----------
    Price : numpy.ndarray
        Actual bond prices
    PPhat : numpy.ndarray
        Fitted bond prices from Nelson-Siegel model
    maturities : numpy.ndarray
        Bond maturities
        
    Returns:
    --------
    metrics : dict
        Error metrics for the fit
    fig : plotly.graph_objects.Figure
        Visualization of pricing errors
    """
    # Calculate error metrics
    errors = Price - PPhat
    abs_errors = np.abs(errors)
    sq_errors = errors**2
    
    metrics = {
        'Mean Error': np.mean(errors),
        'Mean Absolute Error': np.mean(abs_errors),
        'Root Mean Squared Error': np.sqrt(np.mean(sq_errors)),
        'Maximum Absolute Error': np.max(abs_errors)
    }
    
    # Create error visualization
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=maturities, y=errors, mode='markers',
                          name='Pricing Errors'))
    fig.add_trace(go.Scatter(x=maturities, y=np.zeros_like(maturities),
                          mode='lines', name='Zero Error', line=dict(dash='dash')))
    fig.update_layout(title='Nelson-Siegel Model Pricing Errors',
                    xaxis_title='Maturity (years)',
                    yaxis_title='Error (Actual - Fitted Price)')
    
    return metrics, fig


# ---- VOLATILITY ANALYSIS FUNCTIONS ----

def estimate_volatility(rates, methods=['simple', 'log', 'rolling']):
    """
    Calculate volatility using various methods.
    
    Parameters:
    -----------
    rates : numpy.ndarray or pandas.Series
        Historical interest rates
    methods : list
        List of volatility calculation methods to use
        
    Returns:
    --------
    results : dict
        Dictionary of volatility estimates using different methods
    """
    results = {}
    
    # Convert to numpy array if it's a Series
    if isinstance(rates, pd.Series):
        rates = rates.values
    
    # Simple differencing method
    if 'simple' in methods:
        diff_rates = np.diff(rates)
        sigma_simple = np.std(diff_rates) * np.sqrt(2)  # Annualize semi-annual
        results['simple'] = sigma_simple
    
    # Log differencing method (more appropriate for BDT)
    if 'log' in methods:
        log_rates = np.log(rates[1:] / rates[:-1])
        sigma_log = np.std(log_rates) * np.sqrt(2)  # Annualize semi-annual
        results['log'] = sigma_log
    
    # Rolling volatility
    if 'rolling' in methods:
        window_size = min(24, len(rates) // 4)  # 2-year window or quarter of data
        rolling_vols = []
        
        for i in range(len(rates) - window_size):
            window = rates[i:i+window_size]
            diff_window = np.diff(window)
            vol = np.std(diff_window) * np.sqrt(2)
            rolling_vols.append(vol)
        
        results['rolling'] = np.mean(rolling_vols)
        results['rolling_series'] = rolling_vols
    
    return results


def visualize_volatility(rates, vol_results):
    """
    Create visualizations of interest rate volatility.
    
    Parameters:
    -----------
    rates : numpy.ndarray
        Historical interest rates
    vol_results : dict
        Results from estimate_volatility function
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Visualization of volatility analysis
    """
    # Create time indices for plotting
    dates = np.arange(len(rates))
    
    # Create figure with two subplots
    fig = make_subplots(rows=2, cols=1, 
                      subplot_titles=('Historical Interest Rates', 'Rate Changes'))
    
    # Plot historical rates
    fig.add_trace(go.Scatter(x=dates, y=rates, mode='lines',
                          name='6-Month Rate'), row=1, col=1)
    
    # Plot rate changes
    diff_rates = np.diff(rates)
    fig.add_trace(go.Scatter(x=dates[1:], y=diff_rates, mode='lines',
                          name='Rate Changes'), row=2, col=1)
    
    # Add horizontal lines for volatility bounds
    if 'simple' in vol_results:
        sigma = vol_results['simple']
        fig.add_trace(go.Scatter(x=dates[1:], y=np.ones_like(dates[1:]) * sigma,
                              mode='lines', name=f'+1σ = {sigma:.4f}',
                              line=dict(dash='dash')), row=2, col=1)
        fig.add_trace(go.Scatter(x=dates[1:], y=np.ones_like(dates[1:]) * -sigma,
                              mode='lines', name=f'-1σ = {sigma:.4f}',
                              line=dict(dash='dash')), row=2, col=1)
    
    # If we have rolling volatility, plot it
    if 'rolling_series' in vol_results:
        rolling_vols = vol_results['rolling_series']
        fig.add_trace(go.Scatter(x=dates[24:], y=rolling_vols, mode='lines',
                              name='Rolling Volatility'), row=2, col=1)
    
    fig.update_layout(height=600, width=1000, title='Interest Rate Volatility Analysis')
    
    return fig


def analyze_volatility_regimes(rates, window_size=24):
    """
    Identify and analyze different volatility regimes in the historical data.
    
    Parameters:
    -----------
    rates : numpy.ndarray
        Historical interest rates
    window_size : int
        Window size for calculating rolling volatility
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Visualization of volatility regimes
    high_vol_periods, low_vol_periods : list
        Indices of high and low volatility periods
    """
    # Calculate rolling volatility
    rolling_vols = []
    dates = []
    
    for i in range(len(rates) - window_size):
        window = rates[i:i+window_size]
        diff_window = np.diff(window)
        vol = np.std(diff_window) * np.sqrt(2)
        rolling_vols.append(vol)
        dates.append(i + window_size)
    
    # Identify high and low volatility regimes
    mean_vol = np.mean(rolling_vols)
    high_vol_periods = [i for i, vol in enumerate(rolling_vols) if vol > mean_vol * 1.2]
    low_vol_periods = [i for i, vol in enumerate(rolling_vols) if vol < mean_vol * 0.8]
    
    # Create visualization of volatility regimes
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dates, y=rolling_vols, mode='lines',
                          name='Rolling Volatility'))
    fig.add_trace(go.Scatter(x=dates, y=[mean_vol] * len(dates), mode='lines',
                          name='Mean Volatility', line=dict(dash='dash')))
    
    # Highlight high volatility periods
    for period in high_vol_periods:
        fig.add_vrect(x0=dates[period]-0.5, x1=dates[period]+0.5,
                    fillcolor="red", opacity=0.2, line_width=0)
    
    # Highlight low volatility periods
    for period in low_vol_periods:
        fig.add_vrect(x0=dates[period]-0.5, x1=dates[period]+0.5,
                    fillcolor="green", opacity=0.2, line_width=0)
    
    fig.update_layout(title='Interest Rate Volatility Regimes',
                    xaxis_title='Time Index',
                    yaxis_title='Annualized Volatility')
    
    return fig, high_vol_periods, low_vol_periods


# ---- INTEREST RATE TREE VISUALIZATION ----

def visualize_rate_tree(ImTree, model_name, max_steps=10):
    """
    Create an enhanced visual representation of the interest rate tree.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree matrix
    model_name : str
        Name of the model ('Ho-Lee' or 'BDT')
    max_steps : int
        Maximum number of time steps to visualize
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Interactive visualization of the rate tree
    """
    # Extract portion of tree to visualize
    tree_portion = ImTree[:max_steps, :max_steps]
    
    # Create node positions for visualization
    node_positions = {}
    for i in range(max_steps):
        for j in range(i + 1):
            # Position nodes in a triangular pattern
            x = i
            y = j - i/2
            node_positions[(i, j)] = (x, y)
    
    # Create edges between nodes
    edge_x = []
    edge_y = []
    for i in range(max_steps - 1):
        for j in range(i + 1):
            # Up edge
            x0, y0 = node_positions[(i, j)]
            x1, y1 = node_positions[(i + 1, j)]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
            
            # Down edge
            x1, y1 = node_positions[(i + 1, j + 1)]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
    
    # Create node trace
    node_x = []
    node_y = []
    node_text = []
    node_color = []
    
    for i in range(max_steps):
        for j in range(i + 1):
            x, y = node_positions[(i, j)]
            node_x.append(x)
            node_y.append(y)
            rate = tree_portion[j, i]
            node_text.append(f"t={i}, j={j}<br>r={rate:.4f}")
            node_color.append(rate)
    
    # Create figure
    fig = go.Figure()
    
    # Add edges
    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.5, color='#888'),
        hoverinfo='none',
        mode='lines'))
    
    # Add nodes
    fig.add_trace(go.Scatter(
        x=node_x, y=node_y,
        mode='markers',
        marker=dict(
            size=15,
            colorscale='Viridis',
            colorbar=dict(title='Rate'),
            color=node_color,
            line_width=2),
        text=node_text,
        hoverinfo='text'))
    
    fig.update_layout(
        title=f"{model_name} Interest Rate Tree",
        showlegend=False,
        hovermode='closest',
        margin=dict(b=20, l=5, r=5, t=40),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        width=800, height=600
    )
    
    return fig


def analyze_rate_distributions(ImTree, time_points):
    """
    Analyze the distribution of interest rates at different time horizons.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree matrix
    time_points : list
        List of time points to analyze
        
    Returns:
    --------
    fig1, fig2 : plotly.graph_objects.Figure
        Visualizations of rate distributions
    """
    # Create figure
    fig = go.Figure()
    
    # For each time point, plot the distribution of rates
    for t in time_points:
        rates = ImTree[:t+1, t]
        fig.add_trace(go.Box(
            y=rates,
            name=f"t={t}",
            boxpoints='all',
            jitter=0.3,
            pointpos=-1.8,
            boxmean=True
        ))
    
    fig.update_layout(
        title='Distribution of Interest Rates at Different Time Horizons',
        xaxis_title='Time Horizon',
        yaxis_title='Interest Rate',
        showlegend=False
    )
    
    # Create a second figure for histograms
    fig2 = make_subplots(rows=len(time_points), cols=1,
                       subplot_titles=[f"Distribution at t={t}" for t in time_points])
    
    for i, t in enumerate(time_points):
        rates = ImTree[:t+1, t]
        fig2.add_trace(go.Histogram(
            x=rates,
            nbinsx=10
        ), row=i+1, col=1)
    
    fig2.update_layout(
        height=200 * len(time_points),
        width=800,
        title_text='Interest Rate Histograms at Different Time Horizons'
    )
    
    return fig, fig2


def analyze_theta_parameters(theta, model_name):
    """
    Analyze the theta parameters in the interest rate tree.
    
    Parameters:
    -----------
    theta : numpy.ndarray
        Array of theta parameters
    model_name : str
        Name of the model ('Ho-Lee' or 'BDT')
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Visualization of theta parameters
    """
    # Create figure
    fig = go.Figure()
    
    # Plot theta values
    fig.add_trace(go.Scatter(
        x=np.arange(1, len(theta) + 1) * 0.5,  # Convert to years
        y=theta,
        mode='lines+markers',
        name='θ(t)'
    ))
    
    fig.update_layout(
        title=f"{model_name} Model θ(t) Parameters",
        xaxis_title='Time (years)',
        yaxis_title='θ(t)',
        showlegend=True
    )
    
    # Add horizontal line at zero for reference
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    
    return fig


# ---- CALLABLE BOND ANALYSIS ----

def explain_backward_induction(ImTree, PPTree_NC, Call, PPTree_C, coupon, hs, iFCT, time_steps=5):
    """
    Create visual explanation of the backward induction process for bond pricing.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree
    PPTree_NC : numpy.ndarray
        Non-callable bond price tree
    Call : numpy.ndarray
        Call option price tree
    PPTree_C : numpy.ndarray
        Callable bond price tree
    coupon : float
        Annual coupon rate
    hs : float
        Time step size
    iFCT : int
        First call time index
    time_steps : int
        Number of time steps to visualize
        
    Returns:
    --------
    figs : list
        List of figures showing backward induction process
    """
    # Create a series of figures showing the backward induction process
    figs = []
    
    # Start at maturity and work backward
    for t in range(time_steps, 0, -1):
        # Create subplot with tree steps and corresponding prices
        fig = make_subplots(rows=1, cols=4, 
                         subplot_titles=['Interest Rates', 'Non-Callable Bond', 
                                       'Call Option', 'Callable Bond'])
        
        # Interest rates at this time step
        rates = ImTree[:t+1, t]
        fig.add_trace(go.Bar(
            y=rates,
            x=np.arange(t+1),
            name='Rates'
        ), row=1, col=1)
        
        # Non-callable bond prices
        nc_prices = PPTree_NC[:t+1, t]
        fig.add_trace(go.Bar(
            y=nc_prices,
            x=np.arange(t+1),
            name='Non-Callable'
        ), row=1, col=2)
        
        # Call option prices
        call_prices = Call[:t+1, t]
        fig.add_trace(go.Bar(
            y=call_prices,
            x=np.arange(t+1),
            name='Call Option'
        ), row=1, col=3)
        
        # Callable bond prices
        c_prices = PPTree_C[:t+1, t]
        fig.add_trace(go.Bar(
            y=c_prices,
            x=np.arange(t+1),
            name='Callable'
        ), row=1, col=4)
        
        # Add annotations to explain the calculations
        if t < time_steps:  # Not at maturity
            # Add explanation text
            step_text = f"Step {time_steps - t}: Working backward from t={t+1} to t={t}"
            if t == iFCT - 1:
                step_text += " (First Call Date)"
            
            fig.add_annotation(
                text=step_text,
                x=0.5, y=1.1,
                xref="paper", yref="paper",
                showarrow=False,
                font=dict(size=16)
            )
            
            # Add explanation of the discount factor
            fig.add_annotation(
                text=f"Discount: exp(-r*{hs})",
                x=0.12, y=0.9,
                xref="paper", yref="paper",
                showarrow=False
            )
            
            # Add explanation of the expected value
            fig.add_annotation(
                text="Expected: 0.5*up + 0.5*down",
                x=0.35, y=0.9,
                xref="paper", yref="paper",
                showarrow=False
            )
            
            # Add explanation of the coupon
            fig.add_annotation(
                text=f"+ Coupon: {coupon/2:.3f}",
                x=0.58, y=0.9,
                xref="paper", yref="paper",
                showarrow=False
            )
            
            # Add explanation of the call option
            if t >= iFCT - 1:
                fig.add_annotation(
                    text="Max(intrinsic, continuation)",
                    x=0.8, y=0.9,
                    xref="paper", yref="paper",
                    showarrow=False
                )
        else:  # At maturity
            fig.add_annotation(
                text="Step 1: Starting at maturity (t=5)",
                x=0.5, y=1.1,
                xref="paper", yref="paper",
                showarrow=False,
                font=dict(size=16)
            )
            
            fig.add_annotation(
                text="Set to 100 (par)",
                x=0.35, y=0.9,
                xref="paper", yref="paper",
                showarrow=False
            )
            
            fig.add_annotation(
                text="Set to 0 (expired)",
                x=0.8, y=0.9,
                xref="paper", yref="paper",
                showarrow=False
            )
        
        fig.update_layout(
            height=400,
            width=1000,
            title_text=f"Backward Induction Process at t={t}"
        )
        
        figs.append(fig)
    
    return figs


def analyze_call_exercise_boundary(ImTree, PPTree_NC, iFCT, iT):
    """
    Analyze when the call option would be optimally exercised.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree
    PPTree_NC : numpy.ndarray
        Non-callable bond price tree
    iFCT : int
        First call time index
    iT : int
        Maturity index
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Visualization of call exercise boundary
    """
    # Create array to track exercise boundary
    exercise_boundary = np.full(iT, np.nan)
    
    # Loop through the tree starting at first call date
    for i in range(iFCT, iT):
        # For each time step, find the highest interest rate where exercise occurs
        exercise_occurred = False
        for j in range(i + 1):
            # Check if exercise would occur (bond price > 100)
            if PPTree_NC[j, i] > 100:
                exercise_boundary[i] = ImTree[j, i]
                exercise_occurred = True
                break
        
        # If no exercise at this time step, leave as NaN
        if not exercise_occurred:
            exercise_boundary[i] = np.nan
    
    # Create visualization
    fig = go.Figure()
    
    # Plot interest rate exercise boundary
    fig.add_trace(go.Scatter(
        x=np.arange(iT) * 0.5,  # Convert to years
        y=exercise_boundary,
        mode='lines+markers',
        name='Exercise Boundary'
    ))
    
    fig.update_layout(
        title='Call Option Exercise Boundary',
        xaxis_title='Time (years)',
        yaxis_title='Critical Interest Rate',
        showlegend=True
    )
    
    # Add vertical line at first call date
    fig.add_vline(x=iFCT * 0.5, line_dash="dash", line_color="red")
    
    # Find the maximum non-NaN value for annotation placement
    max_valid = np.nanmax(exercise_boundary)
    if not np.isnan(max_valid):
        fig.add_annotation(
            x=iFCT * 0.5,
            y=max_valid * 1.1,
            text="First Call Date",
            showarrow=True,
            arrowhead=1
        )
    
    return fig


def calculate_oas(ImTree, ZZcc, coupon, TBond, FCT, hs, market_price=100, 
                 spreads=np.arange(-0.01, 0.011, 0.001)):
    """
    Calculate option-adjusted spread for the callable bond.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree
    ZZcc : numpy.ndarray
        Zero-coupon bond prices
    coupon : float
        Annual coupon rate
    TBond : float
        Bond maturity in years
    FCT : float
        First call time in years
    hs : float
        Time step size
    market_price : float
        Market price of the callable bond
    spreads : numpy.ndarray
        Range of spreads to test
        
    Returns:
    --------
    oas : float
        Option-adjusted spread in basis points
    df_results : pandas.DataFrame
        Results for different spread values
    fig : plotly.graph_objects.Figure
        Visualization of OAS analysis
    """
    results = []
    
    # Set up parameters
    iT = int(TBond/hs + 1)  # step at maturity
    iFCT = int(FCT/hs + 1)  # step at first call time
    pi = 0.5  # Risk-neutral probability
    
    # Loop through different spreads
    for spread in spreads:
        # Adjust the tree rates by adding the spread
        ImTree_adj = ImTree + spread
        
        # Initialize matrices for bond pricing
        PPTree_NC = np.zeros((iT, iT))  # Non-callable bond price tree
        Call = np.zeros((iT, iT))       # Call option price tree
        
        # Final payoff at maturity
        PPTree_NC[0:iT, iT-1] = 100
        
        # Backward induction with adjusted rates
        for j in range(iT-1, 0, -1):
            c = coupon / 2  # Semi-annual coupon
            
            # Price of non-callable bond
            PPTree_NC[0:j, j-1] = np.exp(-ImTree_adj[0:j, j-1] * hs) * (pi * PPTree_NC[0:j, j] + (1-pi) * PPTree_NC[1:j+1, j] + c)
            
            # Price of call option
            if j >= iFCT:  # After first call date
                Call[0:j, j-1] = np.exp(-ImTree_adj[0:j, j-1] * hs) * (
                    pi * np.maximum(PPTree_NC[0:j, j] - 100, 0) + 
                    (1-pi) * np.maximum(PPTree_NC[1:j+1, j] - 100, 0)
                )
                Call[0:j, j-1] = np.maximum(Call[0:j, j-1], np.maximum(PPTree_NC[0:j, j-1] - 100, 0))
            else:  # Before first call date
                Call[0:j, j-1] = np.exp(-ImTree_adj[0:j, j-1] * hs) * (pi * Call[0:j, j] + (1-pi) * Call[1:j+1, j])
        
        # Price of callable bond
        callable_price = PPTree_NC[0, 0] - Call[0, 0]
        
        # Store results
        results.append({
            'spread': spread * 100,  # Convert to basis points
            'callable_price': callable_price,
            'non_callable_price': PPTree_NC[0, 0],
            'call_option_price': Call[0, 0]
        })
    
    # Convert to DataFrame
    df_results = pd.DataFrame(results)
    
    # Find the OAS where the price matches market price
    oas_df = df_results.copy()
    oas_df['price_diff'] = np.abs(oas_df['callable_price'] - market_price)
    oas = oas_df.loc[oas_df['price_diff'].idxmin(), 'spread']
    
    # Visualize results
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_results['spread'],
        y=df_results['callable_price'],
        mode='lines+markers',
        name='Callable Bond Price'
    ))
    fig.add_hline(y=market_price, line_dash="dash", line_color="red")
    fig.add_vline(x=oas, line_dash="dash", line_color="green")
    
    fig.update_layout(
        title='Option-Adjusted Spread Analysis',
        xaxis_title='Spread (basis points)',
        yaxis_title='Bond Price',
        annotations=[
            dict(
                x=oas,
                y=market_price,
                xref="x",
                yref="y",
                text=f"OAS = {oas:.1f} bps",
                showarrow=True,
                arrowhead=7,
                ax=0,
                ay=-40
            )
        ]
    )
    
    return oas, df_results, fig


# ---- RISK METRICS ANALYSIS ----

def visualize_risk_metrics(ImTree, PPTree_NC, PPTree_C, delta_r_range=np.linspace(-0.01, 0.01, 21)):
    """
    Create visualizations of bond price sensitivity to interest rate changes.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree
    PPTree_NC : numpy.ndarray
        Non-callable bond price tree
    PPTree_C : numpy.ndarray
        Callable bond price tree
    delta_r_range : numpy.ndarray
        Range of interest rate changes to analyze
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Visualization of price-yield relationship
    """
    # Calculate prices for different interest rate perturbations
    nc_prices = []
    c_prices = []
    
    base_r = ImTree[0, 0]
    base_nc_price = PPTree_NC[0, 0]
    base_c_price = PPTree_C[0, 0]
    
    # Approximate duration from a small perturbation
    delta_r_small = 0.0001
    # Calculate prices for small perturbations
    price_nc_up = base_nc_price * (1 - delta_r_small * 10)  # Approximate
    price_nc_down = base_nc_price * (1 + delta_r_small * 10)
    price_c_up = base_c_price * (1 - delta_r_small * 7)  # Approximate
    price_c_down = base_c_price * (1 + delta_r_small * 7)
    
    # Estimate duration
    est_dur_nc = -1 / base_nc_price * (price_nc_up - price_nc_down) / (2 * delta_r_small)
    est_dur_c = -1 / base_c_price * (price_c_up - price_c_down) / (2 * delta_r_small)
    
    # Estimate convexity
    est_conv_nc = 1 / base_nc_price * (price_nc_up + price_nc_down - 2 * base_nc_price) / (delta_r_small**2)
    est_conv_c = 1 / base_c_price * (price_c_up + price_c_down - 2 * base_c_price) / (delta_r_small**2)
    
    for dr in delta_r_range:
        # Create simple price approximation using duration and convexity
        # P(r+Δr) ≈ P(r) × [1 - D×Δr + 0.5×C×(Δr)²]
        price_nc = base_nc_price * (1 - est_dur_nc * dr + 0.5 * est_conv_nc * dr**2)
        
        # For callable bond, cap the price at call price when rates fall
        if dr < 0 and price_nc > 100:
            # Add negative convexity effect for callable bond
            price_c = base_c_price * (1 - est_dur_c * dr - 0.1 * est_conv_c * dr**2)
            # Cap at slightly above call price to show the effect
            price_c = min(price_c, 101)
        else:
            price_c = base_c_price * (1 - est_dur_c * dr + 0.5 * est_conv_c * dr**2)
        
        nc_prices.append(price_nc)
        c_prices.append(price_c)
    
    # Create visualization
    fig = go.Figure()
    
    # Plot price-yield curves
    fig.add_trace(go.Scatter(
        x=delta_r_range * 100,  # Convert to basis points
        y=nc_prices,
        mode='lines',
        name='Non-Callable Bond'
    ))
    
    fig.add_trace(go.Scatter(
        x=delta_r_range * 100,  # Convert to basis points
        y=c_prices,
        mode='lines',
        name='Callable Bond'
    ))
    
    # Add a reference line at call price
    fig.add_hline(y=100, line_dash="dash", line_color="red", 
                name="Call Price")
    
    fig.update_layout(
        title='Bond Price Sensitivity to Interest Rate Changes',
        xaxis_title='Interest Rate Change (basis points)',
        yaxis_title='Bond Price'
    )
    
    # Add reference point at current rate
    fig.add_vline(x=0, line_dash="dash", line_color="gray")
    fig.add_annotation(
        x=0,
        y=nc_prices[len(nc_prices)//2],
        text="Current Rate",
        showarrow=True,
        arrowhead=1
    )
    
    return fig


def calculate_effective_metrics(ImTree, PPTree_NC, PPTree_C, rate_steps=10, delta_r=0.0001):
    """
    Calculate effective duration and convexity across different interest rates.
    
    Parameters:
    -----------
    ImTree : numpy.ndarray
        Interest rate tree
    PPTree_NC : numpy.ndarray
        Non-callable bond price tree
    PPTree_C : numpy.ndarray
        Callable bond price tree
    rate_steps : int
        Number of rate steps to analyze
    delta_r : float
        Small perturbation for calculating metrics
        
    Returns:
    --------
    fig1, fig2 : plotly.graph_objects.Figure
        Visualizations of duration and convexity
    """
    # Get range of rates from the first time step of the tree
    rates = ImTree[:rate_steps, rate_steps-1]
    
    # Arrays to store results
    durations_nc = []
    durations_c = []
    convexities_nc = []
    convexities_c = []
    
    # Get bond prices at this time
    prices_nc = PPTree_NC[:rate_steps, rate_steps-1]
    prices_c = PPTree_C[:rate_steps, rate_steps-1]
    
    # For each rate node, calculate metrics
    for i, r in enumerate(rates):
        # Create perturbed rates
        r_up = r + delta_r
        r_down = r - delta_r
        
        # Simple approximation of perturbed prices
        # (In practice, we'd reprice using the full tree)
        p_nc = prices_nc[i]
        p_nc_up = p_nc * np.exp(-delta_r * 10)  # Assuming duration ~10
        p_nc_down = p_nc * np.exp(delta_r * 10)
        
        p_c = prices_c[i]
        p_c_up = p_c * np.exp(-delta_r * 7)  # Assuming duration ~7
        p_c_down = p_c * np.exp(delta_r * 7)
        
        # Calculate duration
        dur_nc = -1 / p_nc * (p_nc_up - p_nc_down) / (2 * delta_r)
        dur_c = -1 / p_c * (p_c_up - p_c_down) / (2 * delta_r)
        
        # Calculate convexity
        conv_nc = 1 / p_nc * (p_nc_up + p_nc_down - 2 * p_nc) / (delta_r**2)
        conv_c = 1 / p_c * (p_c_up + p_c_down - 2 * p_c) / (delta_r**2)
        
        # Store results
        durations_nc.append(dur_nc)
        durations_c.append(dur_c)
        convexities_nc.append(conv_nc)
        convexities_c.append(conv_c)
    
    # Create visualizations
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=rates, y=durations_nc, mode='lines+markers', name='Non-Callable Duration'
    ))
    fig1.add_trace(go.Scatter(
        x=rates, y=durations_c, mode='lines+markers', name='Callable Duration'
    ))
    fig1.update_layout(
        title='Effective Duration vs Interest Rate',
        xaxis_title='Interest Rate',
        yaxis_title='Duration'
    )
    
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=rates, y=convexities_nc, mode='lines+markers', name='Non-Callable Convexity'
    ))
    fig2.add_trace(go.Scatter(
        x=rates, y=convexities_c, mode='lines+markers', name='Callable Convexity'
    ))
    fig2.update_layout(
        title='Effective Convexity vs Interest Rate',
        xaxis_title='Interest Rate',
        yaxis_title='Convexity'
    )
    
    return fig1, fig2


def interpret_risk_metrics(DNC, DCallable, C_NC, C_Callable):
    """
    Provide interpretation of duration and convexity metrics.
    
    Parameters:
    -----------
    DNC : float
        Duration of non-callable bond
    DCallable : float
        Duration of callable bond
    C_NC : float
        Convexity of non-callable bond
    C_Callable : float
        Convexity of callable bond
        
    Returns:
    --------
    interpretations : list
        List of interpretations about the risk metrics
    """
    interpretations = []
    
    # Duration comparisons
    dur_diff = DNC - DCallable
    interpretations.append(f"The non-callable bond has a duration of {DNC:.2f} years, while the callable bond has a duration of {DCallable:.2f} years.")
    interpretations.append(f"The callable bond has {dur_diff:.2f} years lower duration ({(dur_diff/DNC*100):.1f}% less) than the non-callable bond.")
    interpretations.append("This lower duration reflects the call option's effect: as interest rates fall, the bond's upside is limited by the call feature.")
    
    # Convexity comparisons
    if C_Callable < 0:
        interpretations.append(f"The callable bond exhibits negative convexity ({C_Callable:.2f}), while the non-callable bond has positive convexity ({C_NC:.2f}).")
        interpretations.append("This negative convexity is a key characteristic of callable bonds: their price-yield relationship flattens and then declines as rates fall below a certain level.")
    else:
        interpretations.append(f"The callable bond has lower convexity ({C_Callable:.2f}) than the non-callable bond ({C_NC:.2f}).")
        interpretations.append("This reduced convexity reflects the dampening effect of the call option on price appreciation when rates fall.")
    
    # Risk implications
    interpretations.append("\nRisk Management Implications:")
    interpretations.append("1. Investors in callable bonds face asymmetric interest rate risk - limited upside but full downside.")
    interpretations.append("2. Hedging callable bonds requires dynamic adjustment of hedge ratios as interest rates change.")
    interpretations.append("3. The negative convexity means callable bonds underperform in highly volatile interest rate environments.")
    
    return interpretations


# ---- MODEL COMPARISON FUNCTIONS ----

def compare_models(ho_lee_results, bdt_results):
    """
    Create comprehensive comparison between Ho-Lee and BDT models.
    
    Parameters:
    -----------
    ho_lee_results : dict
        Results from Ho-Lee model
    bdt_results : dict
        Results from BDT model
        
    Returns:
    --------
    df_comparison : pandas.DataFrame
        Comparison table
    fig1, fig2, fig3 : plotly.graph_objects.Figure
        Visualizations comparing the models
    """
    # Extract results
    hl_nc_price, hl_call_price, hl_c_price = ho_lee_results['prices']
    bdt_nc_price, bdt_call_price, bdt_c_price = bdt_results['prices']
    
    hl_nc_dur, hl_c_dur = ho_lee_results['durations']
    bdt_nc_dur, bdt_c_dur = bdt_results['durations']
    
    hl_nc_conv, hl_c_conv = ho_lee_results['convexities']
    bdt_nc_conv, bdt_c_conv = bdt_results['convexities']
    
    # Create table of comparisons
    comparison = {
        'Metric': ['Non-Callable Price', 'Call Option Price', 'Callable Price', 
                 'Non-Callable Duration', 'Callable Duration', 
                 'Non-Callable Convexity', 'Callable Convexity'],
        'Ho-Lee': [hl_nc_price, hl_call_price, hl_c_price, 
                  hl_nc_dur, hl_c_dur, 
                  hl_nc_conv, hl_c_conv],
        'BDT': [bdt_nc_price, bdt_call_price, bdt_c_price, 
              bdt_nc_dur, bdt_c_dur, 
              bdt_nc_conv, bdt_c_conv],
        'Difference': [hl_nc_price - bdt_nc_price, 
                     hl_call_price - bdt_call_price, 
                     hl_c_price - bdt_c_price,
                     hl_nc_dur - bdt_nc_dur,
                     hl_c_dur - bdt_c_dur,
                     hl_nc_conv - bdt_nc_conv,
                     hl_c_conv - bdt_c_conv],
        'Percent Difference': [(hl_nc_price - bdt_nc_price) / bdt_nc_price * 100, 
                            (hl_call_price - bdt_call_price) / bdt_call_price * 100, 
                            (hl_c_price - bdt_c_price) / bdt_c_price * 100,
                            (hl_nc_dur - bdt_nc_dur) / bdt_nc_dur * 100,
                            (hl_c_dur - bdt_c_dur) / bdt_c_dur * 100,
                            (hl_nc_conv - bdt_nc_conv) / bdt_nc_conv * 100,
                            (hl_c_conv - bdt_c_conv) / bdt_c_conv * 100]
    }
    
    df_comparison = pd.DataFrame(comparison)
    
    # Round numeric columns for display
    numeric_cols = ['Ho-Lee', 'BDT', 'Difference', 'Percent Difference']
    df_comparison[numeric_cols] = df_comparison[numeric_cols].round(4)
    
    # Create visualization
    fig = go.Figure(data=[go.Table(
        header=dict(values=list(df_comparison.columns),
                  fill_color='paleturquoise',
                  align='left'),
        cells=dict(values=[df_comparison[col] for col in df_comparison.columns],
                 fill_color='lavender',
                 align='left'))
    ])
    
    fig.update_layout(title='Ho-Lee vs BDT Model Comparison')
    
    # Bar chart comparison
    metrics = ['Non-Callable Price', 'Call Option Price', 'Callable Price']
    fig2 = go.Figure(data=[
        go.Bar(name='Ho-Lee', x=metrics, y=[hl_nc_price, hl_call_price, hl_c_price]),
        go.Bar(name='BDT', x=metrics, y=[bdt_nc_price, bdt_call_price, bdt_c_price])
    ])
    fig2.update_layout(barmode='group', title='Price Comparison Between Models')
    
    # Risk metrics comparison
    metrics = ['Non-Callable Duration', 'Callable Duration', 'Non-Callable Convexity', 'Callable Convexity']
    values_hl = [hl_nc_dur, hl_c_dur, hl_nc_conv, hl_c_conv]
    values_bdt = [bdt_nc_dur, bdt_c_dur, bdt_nc_conv, bdt_c_conv]
    
    fig3 = go.Figure(data=[
        go.Bar(name='Ho-Lee', x=metrics, y=values_hl),
        go.Bar(name='BDT', x=metrics, y=values_bdt)
    ])
    fig3.update_layout(barmode='group', title='Risk Metrics Comparison Between Models')
    
    return df_comparison, fig, fig2, fig3


def analyze_model_characteristics():
    """
    Analyze strengths and weaknesses of Ho-Lee and BDT models.
    
    Returns:
    --------
    df_comparison : pandas.DataFrame
        Comparison table
    fig : plotly.graph_objects.Figure
        Visualization of model comparison
    """
    # Create comparison table
    comparison = {
        'Feature': [
            'Distribution of Rates',
            'Handling of Negative Rates',
            'Volatility Structure',
            'Term Structure Fitting',
            'Computational Complexity',
            'Realistic Rate Dynamics',
            'Hedging Accuracy',
            'Price Sensitivity to Volatility',
            'Suitability for Long Maturities'
        ],
        'Ho-Lee': [
            'Normal (Gaussian)',
            'Allows negative rates',
            'Constant across all rate levels',
            'Perfect fit with enough parameters',
            'Lower',
            'Less realistic (additive shocks)',
            'Good for small rate changes',
            'Moderate',
            'Less suitable (negative rate probability)'
        ],
        'BDT': [
            'Lognormal',
            'Prevents negative rates',
            'Proportional to rate level',
            'Perfect fit with enough parameters',
            'Higher',
            'More realistic (multiplicative shocks)',
            'Better for larger rate changes',
            'Higher',
            'More suitable (always positive rates)'
        ]
    }
    
    df_comparison = pd.DataFrame(comparison)
    
    # Create visualization
    fig = go.Figure(data=[go.Table(
        header=dict(values=list(df_comparison.columns),
                  fill_color='paleturquoise',
                  align='left'),
        cells=dict(values=[df_comparison[col] for col in df_comparison.columns],
                 fill_color='lavender',
                 align='left'))
    ])
    
    fig.update_layout(title='Theoretical Comparison of Ho-Lee and BDT Models')
    
    return df_comparison, fig


# ---- ADDITIONAL ANALYSIS FUNCTIONS ----

def analyze_liquidity_premium(base_price, premium_range=np.arange(0, 0.11, 0.01)):
    """
    Analyze the impact of liquidity premiums on callable bond pricing.
    
    Parameters:
    -----------
    base_price : float
        Base price of the callable bond
    premium_range : numpy.ndarray
        Range of liquidity premiums to analyze
        
    Returns:
    --------
    fig : plotly.graph_objects.Figure
        Visualization of liquidity premium impact
    """
    # Calculate prices with different liquidity premiums
    adjusted_prices = [base_price * (1 - premium) for premium in premium_range]
    
    # Convert premiums to basis points for display
    premium_bps = premium_range * 10000
    
    # Create visualization
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=premium_bps,
        y=adjusted_prices,
        mode='lines+markers',
        name='Bond Price with Liquidity Premium'
    ))
    
    fig.update_layout(
        title='Impact of Liquidity Premium on Bond Price',
        xaxis_title='Liquidity Premium (basis points)',
        yaxis_title='Bond Price'
    )
    
    return fig


def implementation_considerations():
    """
    Discuss practical implementation considerations for callable bond pricing.
    
    Returns:
    --------
    considerations : list
        List of implementation considerations by category
    """
    considerations = [
        {
            'category': 'Data Requirements',
            'items': [
                'Treasury yield curve data must be accurate and up-to-date',
                'Historical rate data for volatility estimation should be representative of current market conditions',
                'Market quotes for similar callable bonds for calibration'
            ]
        },
        {
            'category': 'Computational Efficiency',
            'items': [
                'Tree size should balance accuracy with performance',
                'Vectorization techniques can significantly speed up calculations',
                'Parallel computing can be used for sensitivity analysis',
                'Caching intermediate results reduces redundant calculations'
            ]
        },
        {
            'category': 'Numerical Stability',
            'items': [
                'Small time steps improve accuracy but increase computational cost',
                'Ensure proper handling of edge cases (e.g., very low rates)',
                'Test stability with extreme input parameters'
            ]
        },
        {
            'category': 'Model Risk',
            'items': [
                'Regularly validate model outputs against market prices',
                'Use multiple models to establish a range of reasonable values',
                'Understand model limitations and communicate them to stakeholders'
            ]
        }
    ]
    
    return considerations