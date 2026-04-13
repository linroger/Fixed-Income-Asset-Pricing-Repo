%% Commands
clear all; close all; clc

part1=0; % put = 1 to do part 1
part2=1; % put = 1 to do part 2. It only works if part1=0.


%%a
% PART I: TIPS
if part1==1
    
DataR = readtable('DataTIPS.xlsx','Sheet','TIPS_01152013','Range','C6:E29');
DataR = table2array(DataR);
BondMatR = readtable('DataTIPS.xlsx','Sheet','TIPS_01152013','Range','G6:G29');
BondMatR = table2array(BondMatR);

MatR=readtable('DataTIPS.xlsx','Sheet','TIPS_01152013','Range','AT6:BY29');
MatR = table2array(MatR);
CashFlowR = readtable('DataTIPS.xlsx','Sheet','TIPS_01152013','Range','M6:AR29');
CashFlowR = table2array(CashFlowR);
MaturityR = MatR()

%MatR=xlsread('DataTIPS.xlsx','TIPS_01152013','AT6:BY29');       % Maturity Matrix (N x T) where N=number of bonds, T=max number of maturities.
%CashFlowR=xlsread('DataTIPS.xlsx','TIPS_01152013','M6:AR29'); % This is the cash flow matrix (N x T). Cash flow of each bond corresponding to each maturity.


BidR=DataR(:,2); AskR=DataR(:,3); 
PriceR=(BidR+AskR)/2;

% Use Nelson Siegel Model.

options=optimset('Display','iter','MaxFunEvals',50000,'MaxIter',50000,'TolFun',10^-10,'TolX',10^-10); % these are options that define the default in the numerical procedure

vecR0=[ 1.3774   -2.1906   -6.7484  244.0966]/100;                  % use solution as starting value.

%[vecR,JJ]=fminunc('NLLS',vecR0,options,PriceR, MatR, CashFlowR);    % minimization algorithm. The 'NLLS' calls the matlab file with the minimization. 
[vecR,JJ]=fminsearch('NLLS',vecR0,options,PriceR, MatR, CashFlowR);    % minimization algorithm. The 'NLLS' calls the matlab file with the minimization. 

% translate solution back in "formulas"
th0R=vecR(1); th1R=vecR(2); th2R=vecR(3); laR=vecR(4);

[J,PPhatR]=NLLS(vecR,PriceR, MatR, CashFlowR);

figure(1)
plot(BondMatR,PPhatR,'O',BondMatR,PriceR,'*')
legend('Fitted','Data','location','northwest')
xlabel('Maturity')
ylabel('Price')
title('TIPS') 
saveas(gcf,'figures/hw4_TIPS','epsc')

hs=1/2;         % time step 
T=[hs:hs:30]';  %times
YccR=th0R+(th1R+th2R)*(1-exp(-T/laR))./(T/laR)-th2R*exp(-T/laR); % real yield

% Real Discount
ZZccR=exp(-YccR.*T);

figure(2)
plot(T,ZZccR,'linewidth',2);
xlabel('Maturity')
ylabel('Z')
title('Real Discount')
saveas(gcf,'figures/hw4_TIPS_Z','epsc')

figure(3)
plot(T,YccR,'linewidth',2);
xlabel('Maturity')
ylabel('Yield')
title('Real Yield')
saveas(gcf,'figures/hw4_TIPS_yield','epsc')


% Do Nominal Rates

%DataN=xlsread('DataTIPS','Treasuries_01152013','B4:I303');      
%MatN=xlsread('DataTIPS.xlsx','Treasuries_01152013','BT4:EA303');       % Maturity Matrix (N x T) where N=number of bonds, T=max number of maturities.
%CashFlowN=xlsread('DataTIPS.xlsx','Treasuries_01152013','K4:BR303'); % This is the cash flow matrix (N x T). Cash flow of each bond corresponding to each maturity.

DataN = readtable('DataTIPS','Sheet','Treasuries_01152013','Range','B7:I306');
BondMatN = readtable('DataTIPS','Sheet','Treasuries_01152013','Range','BT7:EA306');
CashFlowN = readtable('DataTIPS','Sheet','Treasuries_01152013','Range','K7:BR306');

DataN = table2array(DataN);
BondMatN = table2array(BondMatN);
CashFlowN = table2array(CashFlowN);



Bid=DataN(:,4); Ask=DataN(:,5); 
CleanPrice=(Bid+Ask)/2;
AccrInt=DataN(:,8)/2;
    
    % Compute Dirty Prices
    PriceN=AccrInt+CleanPrice;

% Use Nelson Siegel Model.

options=optimset('Display','iter','MaxFunEvals',50000,'MaxIter',50000,'TolFun',10^-10,'TolX',10^-10); % these are options that define the default in the numerical procedure


vec0=[3.9533   -2.6185   -7.3917  200.9313]/100; % use solution as starting value.

%[vec,JJ]=fminunc('NLLS',vec0,options,PriceN, MatN, CashFlowN);    % minimization algorithm. The 'NLLS' calls the matlab file with the minimization. 
[vec,JJ]=fminsearch('NLLS',vec0,options,PriceN, BondMatN, CashFlowN);    % minimization algorithm. The 'NLLS' calls the matlab file with the minimization. 


% translate solution back in "formulas"
th0=vec(1); th1=vec(2); th2=vec(3); la=vec(4);

[J,PPhat]=NLLS(vec,PriceN, BondMatN, CashFlowN);

figure
plot(DataN(:,7),PPhat,'O',DataN(:,7),PriceN,'*')
legend('Fitted','Data')
xlabel('Maturity')
ylabel('Price')
title('Treasuries') 
saveas(gcf,'figures/hw4_TBonds','epsc')

Ycc=th0+(th1+th2)*(1-exp(-T/la))./(T/la)-th2*exp(-T/la); % nominal rate


% Nominal Discount
ZZcc=exp(-Ycc.*T);

% Fwd rates
FWD=-log(ZZcc(2:end)./ZZcc(1:end-1))/hs;
FWD=[Ycc(1);FWD];

figure
plot(T,ZZcc,'linewidth',2);
xlabel('Maturity')
ylabel('Z')
title('Nominal Discount')
saveas(gcf,'figures/hw4_TBonds_Z','epsc')

figure
plot(T,Ycc,T,FWD,'--','linewidth',2);
xlabel('Maturity')
ylabel('Yield')
legend('yield','forward')
title('Nominal Yield and Forward')
saveas(gcf,'figures/hw4_TBonds_Yield_Fwd','epsc')


% Break Even Rates (CC)

pi = Ycc-YccR;

figure
plot(T,pi,'linewidth',2);
xlabel('Maturity')
ylabel('Rate')
title('Break Even Rate')
saveas(gcf,'figures/hw4_Breakeven','epsc')

end


%%
if part2==1

disp('==================================================================')
disp('PART 1 - SWAP SPREAD TRADES')
disp('==================================================================')


%% Examine Historical Data

%%% Load and Prep Data %%%
load H15_SWAPS.txt    

II=find(isnan(H15_SWAPS(:,3))==0); % elimiinate NaN's
H15_SWAPS=H15_SWAPS(II,:);         % redefine data without NaN's

Dates=H15_SWAPS(:,1);              % dates
LIBOR=H15_SWAPS(:,2);              % LIBOR rates
Repo=H15_SWAPS(:,3);               % Repo rates
Swaps=H15_SWAPS(:,4:11);           % Swap rates across maturity
CMT = H15_SWAPS(:,12:end);         % US Treasury constant maturity rates


%%% Plot History %%%
DatesHistory=linspace(2000.5,2008.5,length(Dates));  %used for plot axis
linethick=1;

% Creat a plot
figure
hold all    % "hold all" makes sure the next plots are plotted "on top of each other"
plot(DatesHistory,Swaps(:,5)-CMT(:,4),'linewidth',linethick)    % plot Swap Spread
plot(DatesHistory,LIBOR(:,1)-Repo(:,1),'-.','linewidth',linethick) % plot LIBOR - Repo spread
title('5 year Swap Spread and Funding Spread over time')
legend('Swap Spread','Funding Spread')
saveas(gcf,'figures/hw4_2_history','epsc')



%% Load and Prep Swap and Treasury Data for trading exercise

clear all           % clear all of the data before, to avoid overlap in definitions

linethick=2;        %for use with plots
freq=2;

% load prices for 5 year T-note
fileload=1;             % put = 1 for the first time to load the data. The routine saves it as mat file. For speed, later put = 0 once the mat file is created.
if fileload==1  
    %first time use this to read data and format
    %data=xlsread('HW4_Data','Daily_Bond_Swaps','B14:AC358');
    data = readtable('HW4_Data.xls','Sheet','Daily_Bond_Swaps','Range','B14:AC358');
    data = table2array(data);
    QuoteDates=data(:,1);
    MatDates=data(:,2);
    Coupon=data(:,3);
    bid=data(:,4);
    ask=data(:,5);
    maturity=data(:,6);
    AccInt=data(:,7);
    LIBOR=data(:,8);
    Repo=data(:,9);
    SWAPS=data(:,10:17);
    CMT = data(:,18:end);
    
    save swap_spread_data_update2023
else
    %after first time use this to load quickly
    load swap_spread_data_update2023
end
PriceTnote=(bid+ask)/2;




        
%% Setup Trade
% Examine the usual side of the trade. At the end take negative to get
% profit on other side of the trade.

% (A) reverse Repo the 30 year note, and short in to the market.
%      Pay coupon and receive Repo rate
% (B) enter swap, receive fixed swap rate, pay floating, 3 M LIBOR


Swap30=SWAPS(:,end);        % time series of 30-year swap rates
SwapRate=Swap30(1);         % 30-year swap rate at trade date
CouponRate=Coupon(1);       % Bond coupon rate
SS=SwapRate-CouponRate;     % Swap Spread
LRS=LIBOR(1)-Repo(1);       % LIBOR-Repo Spread

disp('Swap Spread minus Carry')
disp(100*(SS-LRS));

% Yield to maturity of Note is
YTM=YTMsolver(PriceTnote(1),CouponRate,freq,5);

%   LIBOR Swap curve at time 0 (this only required for later plot)  
    DataMat=[.25 1:5 7 10 30];   % maturity points given by data
    IntMat=[0.25:0.25:30];       % desired points on curve to do interpolation
    IntSwap=interp1(DataMat,[LIBOR(1);SWAPS(1,:)'],IntMat,'makima'); % interpolated swap curve at quarterly frequency 

    %Compute Discounts of Swap
    ZL(1)=1./(1+LIBOR(1)/100*0.25);
    for jj=2:length(IntSwap)
        ZL(jj)=(1-IntSwap(jj)/100*0.25*sum(ZL(1:jj-1)))./(1+IntSwap(jj)/100*0.25);
    end

    LIBOR_Curve_0=-log(ZL)./IntMat;

% POSITION OF TRADE    
position=1e8; % size of trade = 100 million
Tnotes=position/(PriceTnote(1)+AccInt(1));  % numbers of T-notes bought 



%% Trade Value after one Quarter

ValueTNotes(1)=Tnotes*(PriceTnote(1)+AccInt(1));        % Value of notes on the first date
ValueRepo(1)=position-Tnotes*(PriceTnote(1)+AccInt(1)); % Value of notes on the second date
SwapSpread(1)=SS;                                       % Swap Spread

% One quarter later
Today = 20090518;

% find this date in dataset 
idxToday=find(Today==QuoteDates);

% compute cash flows
CF_SS_Today=Tnotes*1/2*CouponRate*1/2-position*1/4*SwapRate/100 ; % assume you get accrued interest this quarter
CF_LRS_Today= position*1/4*LIBOR(1)/100- position*1/4*Repo(1)/100;   % Cash flow at t depends on rates at t-delta (delta = 0.5)

% compute value of position
ValueTNotes_Today=Tnotes*(PriceTnote(idxToday)+AccInt(idxToday));
ValueRepo_Today=ValueTNotes_Today-position ;

% to value the old swap, we must first extract the LIBOR curve
 %Compute LIBOR Curve Z^{LIBOR}(t;T) by INTERPOLATION
    DataMat=[.25 1:5 7 10 30];   % maturity points given by data
    IntMat=[0.25:0.25:30];       % desired points on curve to do interpolation
    IntSwap=interp1(DataMat,[LIBOR(idxToday);SWAPS(idxToday,:)'],IntMat,'makima'); % interpolated swap curve at quarterly frequency 
a = IntSwap';
    %Compute Discounts of Swap
    ZL(1)=1./(1+LIBOR(idxToday)/100*0.25);
    for jj=2:length(IntSwap)
        ZL(jj)=(1-IntSwap(jj)/100*0.25*sum(ZL(1:jj-1)))./(1+IntSwap(jj)/100*0.25);
    end
    LIBOR_Curve_Today=-log(ZL)./IntMat;
    
    % Given swap curve, value swap as long fixed coupon rate and
    % short floating. (Recall to adjust for the maturity)
    npay=30*4-1; % number of payments left AFTER today
    ValueSwap_Today=position*(1-(SwapRate/100*0.25*sum(ZL(1:npay))+ZL(npay)));  % value of the swap

    disp('Total Values on May 8, 2009')
    disp('Repo,  Swap , Swap + Repo')
    disp([ValueRepo_Today,ValueSwap_Today,ValueSwap_Today+ValueRepo_Today])
    
    
figure
plot(IntMat,LIBOR_Curve_0,IntMat,LIBOR_Curve_Today,'--','linewidth',2)
title('LIBOR curve on Feb 2 and May 18, 2009')
xlabel('Maturity')
ylabel('yield')
legend('Feb 2, 2009','May 8,2009')


%% Optional Part

% Dates used in the exercise (quarterly frequency)
swap_dates=[20090217;20090518;20090817;20091117;20100217;20100517];
Nsdates=length(swap_dates);

% initialize vectors
CFswap=zeros(Nsdates,1);
CFrepo=zeros(Nsdates,1);
CFtnote=zeros(Nsdates,1);
CFtotal=zeros(Nsdates,1);
CF_SS=zeros(Nsdates,1);
CF_LRS=zeros(Nsdates,1);

ValueSwap=zeros(Nsdates,1);
ValueTNotes=zeros(Nsdates,1);
ValueRepo=zeros(Nsdates,1);

SwapSpread=zeros(Nsdates,1);
SwapSpread(1)=SS;

DATASWAP=zeros(Nsdates,9); %each column is a swap maturity including 3mo LIBOR

%set frequency of coupon payoffs (accrue every quarter or semiannually)
coup_freq=4;
CoupIdx=ones(Nsdates+1,1);
if coup_freq==2
    CoupIdx(1:2:Nsdates+1)=0;
end

idx=1;

for ii=2:Nsdates
    % Cash Flows
    % calculated in a few ways - don't need all of them
    CFswap(ii)=position*1/4*(SwapRate/100-LIBOR(idx)/100);
    CFrepo(ii)=position*1/4*Repo(idx)/100;
    CFtnote(ii)=Tnotes*1/2*CouponRate*1/2*CoupIdx(ii);
    CFtotal(ii)=CFswap(ii)+CFrepo(ii)-CFtnote(ii);
    CF_SS(ii)=Tnotes*1/2*CouponRate*1/2-position*1/4*SwapRate/100;
    CF_LRS(ii)=position*1/4*LIBOR(idx)/100-position*1/4*Repo(idx)/100;
    %notice that CF_SS would be the same for all dates if we had more
    
    % update index idx (recall time lag: Cash at T depend on rates at T-Delta
    idx=find(swap_dates(ii)==QuoteDates);

    % Valuation (for mark to market)
    ValueTNotes(ii)=Tnotes*(PriceTnote(idx)+AccInt(idx));
    ValueRepo(ii) = ValueTNotes(ii)-position;   
    %{
    At reset dates, the amount of cash with Repo Dealer still NN
    unless we change collateral because of change in
    prices. For instance, if ValueTNotes increases, Repo
    Dealer will want more cash collateral.
    %}
    
    %{
    Value Old Swap (with swap rate = SwapRate above), but with new rates
    Note that we have to consider the new maturity
    %}
    
    %Compute LIBOR Curve Z^{LIBOR}(t;T) by INTERPOLATION
    DataMat=[.25 1:5 7 10 30];  % points given by data
    IntMat=[0.25:0.25:30];       % desired points on curve
    IntSwap=interp1(DataMat,[LIBOR(idx);SWAPS(idx,:)'],IntMat); 

    %Compute Discounts of Swap
    DATASWAP(ii,:)=[[LIBOR(idx);SWAPS(idx,:)']'];
    ZL(1)=1./(1+LIBOR(idx)/100*0.25);
    for jj=2:length(IntSwap)
        ZL(jj)=(1-IntSwap(jj)/100*0.25*sum(ZL(1:jj-1)))./(1+IntSwap(jj)/100*0.25);
    end
    
    % Given swap curve, value swap as long fixed coupon rate and
    % short floating. (Recall to adjust for the maturity)
    npay=30*4-(ii-1); % number of payments left AFTER today
    ValueSwap(ii)=position*(1-(SwapRate/100*0.25*sum(ZL(1:npay))+ZL(npay)));
    
    % record swap spread, for later plot
    SwapSpread(ii)=Swap30(idx)-CMT(idx,end);

end



%% Plot Results of Trade

%date axes for plots
DatesCF=[2009+1.5/12,2009+4.5/12,2009+7.5/12,2009+10.5/12,2010+1.5/12,2010+4.5/12];
DatesCFString=['17 Feb 2009'
               '18 May 2009'
               '18 Aug 2009'
               '17 Nov 2009'
               '17 Feb 2010'
               '17 May 2010'];
           
DatesValue=[2009+1.5/12,2009+4.5/12,2009+6/12];
DatesValueString=['17 Feb 2009'
                  '18 May 2009'
                  '18 Aug 2009'
                  '17 Nov 2009'
                  '17 Feb 2010'
                  '17 May 2010'];
              
DatesDaily=linspace(2009+2/12,2010+6/12,length(Repo));



figure
plot([1:Nsdates],-CFtotal,'linewidth',linethick)
ylabel('Cash Flows')
title('Net Cash Flows of Trade')
set(gca,'XTick',[1:Nsdates])
set(gca,'XTickLabel',DatesCFString)
saveas(gcf,'figures/hw4_2_CFnet','epsc')


figure
subplot(2,1,1)
hold all
plot(DatesDaily,Repo,'linewidth',linethick)
plot(DatesDaily,LIBOR,'-.','linewidth',linethick)
ylabel('rates')
legend('Repo','LIBOR')
title('A. Repo and LIBOR')
subplot(2,1,2)
hold all
plot(DatesDaily,LIBOR-Repo,'linewidth',linethick)
ylabel('rates')
title('B. LIBOR - Repo spread')
saveas(gcf,'figures/hw4_2_LRS','epsc')


figure
hold all
plot([1:Nsdates],CF_SS,'linewidth',linethick)
plot([1:Nsdates],CF_LRS,'-.','linewidth',linethick)
set(gca,'XTick',[1:Nsdates+1])
set(gca,'XTickLabel',DatesCFString)
ylabel('Cash Flows')
legend('Short Swap Spread','LIBOR-Repo','location','se')
title('Cash Flows')
saveas(gcf,'figures/hw4_2_CF','epsc')

figure
hold all
plot([1:6],ValueSwap,'linewidth',linethick)
plot([1:6],ValueRepo,'-.','linewidth',linethick)
set(gca,'XTick',[1:6])
set(gca,'XTickLabel',DatesValueString)
ylabel('market values')
legend('Swap','Net Repo = N \times P(t;T)-100','location','sw')
title('Value of Short Swap and Repo')
saveas(gcf,'figures/hw4_2_valuecomp','epsc')

figure
subplot(2,1,1)
plot([1:6],ValueSwap+ValueRepo,'linewidth',linethick)
set(gca,'XTick',[1:6])
set(gca,'XTickLabel',DatesValueString)
ylabel('Net Position')
title('Total Value of Short Swap Spread Position')
subplot(2,1,2)
plot([1:6],SwapSpread,'linewidth',linethick)
set(gca,'XTick',[1:6])
set(gca,'XTickLabel',DatesValueString)
ylabel('Swap Spread')
title('Swap Spread')

saveas(gcf,'figures/hw4_2_valuenet','epsc')

end
