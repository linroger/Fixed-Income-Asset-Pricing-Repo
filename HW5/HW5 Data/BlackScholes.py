import numpy as np
from scipy.stats import norm

def BSfwd(F, X, Z, sigma, T, CallF):
    """
    Black's formula for pricing options on forward rates
    
    Parameters:
    -----------
    F : float or array_like
        Forward rate
    X : float
        Strike rate
    Z : float or array_like
        Discount factor
    sigma : float
        Volatility
    T : float or array_like
        Time to maturity
    CallF : int
        1 for call option, 2 for put option
    
    Returns:
    --------
    price : float or array_like
        Option price
    """
    
    # Convert inputs to numpy arrays for vectorized operations
    F = np.array(F) if hasattr(F, '__len__') else np.array([F])
    Z = np.array(Z) if hasattr(Z, '__len__') else np.array([Z])
    T = np.array(T) if hasattr(T, '__len__') else np.array([T])
    
    # Ensure arrays are the same length
    n = max(len(F), len(Z), len(T))
    if len(F) == 1 and n > 1:
        F = np.repeat(F, n)
    if len(Z) == 1 and n > 1:
        Z = np.repeat(Z, n)
    if len(T) == 1 and n > 1:
        T = np.repeat(T, n)
    
    # Black's formula calculations
    d1 = (np.log(F/X) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    
    if CallF == 1:  # Call option
        price = Z * (F * norm.cdf(d1) - X * norm.cdf(d2))
    else:  # Put option
        price = Z * (X * norm.cdf(-d2) - F * norm.cdf(-d1))
    
    # Return scalar if only one value
    if len(price) == 1:
        return price[0]
    return price