%% Commands
clear all; close all; clc

part1=1; % put = 1 to do part 1
part2=1; % put = 1 to do part 2. It requires part 1 to do one of the exercises 



%%
if part1==1
disp('==================================================================')
disp('PART 1 - PRINCIPAL COMPONENT ANALYSIS')
disp('==================================================================')

%% data preparation, yields, zeros

% read data
data = readtable('FBYields_2024_SOLUTION.xlsx','Sheet','FBYields','Range','A6:I864');
data = table2array(data(:,[1 3:end])); % eliminate second column (not used here)

% Create data for excel 

YY=data(1:end,2:end);
T=length(YY);

Mat     =[1/12,3/12,1:5]';
MatInt  = [.5:.5:5]';

yields=zeros(T,length(MatInt));
for ii=1:T
    yields(ii,:)=interp1(Mat',YY(ii,:),MatInt','PCHIP');
end

excelout = table(data(:,1),yields);
filename = 'interpolation.xlsx';
writetable(excelout,filename)
clear yields


% find dates
date1 = 20090331; I_1 = find(data(:,1)==date1);
date2 = 20090430; I_2 = find(data(:,1)==date2);

% term structure on the two dates
Mat     =[1/12,3/12,1:5]';
MatInt  = [.5:.5:5]';
yields1 = data(I_1,2:end)'/100; % put in decimals
yields2 = data(I_2,2:end)'/100; % put in decimals

% compute relevant yields at semi-annual frequencies
Y_Int_1 = interp1(Mat,yields1,MatInt,'PCHIP');
Y_Int_2 = interp1(Mat,yields2,MatInt,'PCHIP');

% compute zeros
Z1=exp(-Y_Int_1.*MatInt);
Z2=exp(-Y_Int_2.*MatInt);

% plot results
figure;
plot(MatInt,Y_Int_1,MatInt,Y_Int_2,':','linewidth',2)
title('Change in the term structure between March 31st and April 30th');
xlabel('Maturity');
ylabel('Yield')
legend('March 31, 2009','April 30,2009');
%saveas(gcf,'figures/hw3_yieldc','epsc')


%% Compute value of LIF on both cases

freq=2;    
coup_fix=10;
TT=5;

CF_fixed=(coup_fix/freq)*ones(TT*freq,1);
CF_fixed(end)=CF_fixed(end)+100;

P_Fixed1=Z1(1:TT*freq)'*CF_fixed;
P_Fixed2=Z2(1:TT*freq)'*CF_fixed;
P_Float=100;
P_zero1=100*Z1(TT*freq);
P_zero2=100*Z2(TT*freq);
P_LIF1=P_Fixed1-2*P_Float + 2*P_zero1;
P_LIF2=P_Fixed2-2*P_Float + 2*P_zero2;

disp(' ')
disp('P_LIF March, P_LIF April')
disp([P_LIF1, P_LIF2,])

dr=mean(Y_Int_2-Y_Int_1);
D_LIF_HW2=11.29;
C_LIF_HW2=58.45;

dPP_D = -D_LIF_HW2*dr;
dPP_D_C = -D_LIF_HW2*dr + 1/2*C_LIF_HW2*dr^2;

disp(' ')
disp('Dur-based  Dur/Conv-based   Actual ')
disp('Return (%)   Return (%)   Return (%)')
disp([dPP_D*100,dPP_D_C*100,  (P_LIF2-P_LIF1)./P_LIF1*100])




%% Calculating Principal Components

YY=data(1:I_1-1,2:end);
T=length(YY);

% for each month, interpolate on the relevant horizon, to compute proper
% betas for the duration
yields=zeros(T,length(MatInt));
for ii=1:T
    yields(ii,:)=interp1(Mat',YY(ii,:),MatInt','PCHIP');
end




dy=diff(yields);
SIGMA=cov(dy);
[V E]=eig(SIGMA);
E=diag(E);
mm=length(E);

% component 1

z1=dy*V(:,mm);
Level=cumsum(z1);
z11=[ones(T-1,1),z1];

b1=inv(z11'*z11)*z11'*dy;  % first component (note: first component is just the second row. The first is just the intercept)
e1=dy-z11*b1; % residuals

RSS1=diag(e1'*e1);  %Residual sum of squares
sisq1=RSS1/(T-3);
t1=b1./(sqrt(diag(inv(z11'*z11))*sisq1'));

% component 2

z2=e1*V(:,mm-1);
Slope=cumsum(z2);

z22=[ones(T-1,1),z1,z2];
b2=inv(z22'*z22)*z22'*dy;  % second component
e2=dy-z22*b2; % residuals

RSS2=diag(e2'*e2);
sisq2=RSS2/(T-3);
t2=b2./(sqrt(diag(inv(z22'*z22))*sisq2'));

% component 3
% component 2

z3=e2*V(:,mm-2);
Curv=cumsum(z3);

z33=[ones(T-1,1),z1,z2,z3];
b3=inv(z33'*z33)*z33'*dy;  % second component
e3=dy-z33*b3; % residuals

RSS3=diag(e3'*e3);
sisq3=RSS3/(T-3);
t3=b3./(sqrt(diag(inv(z33'*z33))*sisq3'));


betas=b3(2:4,:);
disp('betas: 6 months - 5 years')
disp(betas)

figure
plot(MatInt,betas(1,:),MatInt,betas(2,:),MatInt,betas(3,:),':','linewidth',2)
title('Factors');
xlabel('Maturity');
ylabel('Factor Beta')
legend('Level','Slope','Curvature');
%saveas(gcf,'figures/hw3_factor_beta','epsc')

BegDate=1952.5;
EndDate=2009+2/12;
NDates=length(Level)-1;
DatePlot=BegDate+(EndDate-BegDate)*[0:NDates]/NDates; % make a vector of dates for the plot
figure
subplot(3,1,1)
plot(DatePlot,Level,'linewidth',2)
title('Level Factor');
subplot(3,1,2)
plot(DatePlot,Slope,'linewidth',2)
title('Slope Factor');
subplot(3,1,3)
plot(DatePlot,Curv,'linewidth',2)
title('Curvature Factor');
%saveas(gcf,'figures/hw3_factors','epsc')


Diff_Level=dy*betas(1,:)';
Diff_Slope=dy*betas(2,:)';
Diff_Curv=dy*betas(3,:)';
   

%% Computing factor durations of LIF
   
maturity=MatInt'; % redegine some variables, to use same codes as HW2
stripweights=(Z1(1:freq*TT)/P_Fixed1)*(coup_fix/2);  % we use the "1" price above, as it refers to March
stripweights(end)=stripweights(end)+(Z1(freq*TT)*100)/P_Fixed1;    %principal weight

% level
D_Fixed_L=stripweights'*(maturity(1:freq*TT).*betas(1,1:freq*TT))';
D_Float_L=1/freq*betas(1,1);
D_Zero_L=maturity(freq*TT).*betas(1,freq*TT);
%take weighted average of durations
D_LIF_L=(P_Fixed1*D_Fixed_L-2*P_Float*D_Float_L + 2*100*Z1(freq*TT)*D_Zero_L)/P_LIF1;

% slope
D_Fixed_S=stripweights'*(maturity(1:freq*TT).*betas(2,1:freq*TT))';
D_Float_S=1/freq*betas(2,1);
D_Zero_S=maturity(freq*TT).*betas(2,freq*TT);
%take weighted average of durations
D_LIF_S=(P_Fixed1*D_Fixed_S-2*P_Float*D_Float_S + 2*100*Z1(freq*TT)*D_Zero_S)/P_LIF1;

% curvature
D_Fixed_C=stripweights'*(maturity(1:freq*TT).*betas(3,1:freq*TT))';
D_Float_C=1/freq*betas(3,1);
D_Zero_C=maturity(freq*TT).*betas(3,freq*TT);
%take weighted average of durations
D_LIF_C=(P_Fixed1*D_Fixed_C-2*P_Float*D_Float_C + 2*100*Z1(freq*TT)*D_Zero_C)/P_LIF1;


Diff_Level_March_April=betas(1,:)*[Y_Int_2-Y_Int_1];
Diff_Slope_March_April=betas(2,:)*[Y_Int_2-Y_Int_1];
Diff_Curv_March_April=betas(3,:)*[Y_Int_2-Y_Int_1];

dPP_Factors=-D_LIF_L*Diff_Level_March_April-D_LIF_S*Diff_Slope_March_April;
dPP_Factors_with_Curv=-D_LIF_L*Diff_Level_March_April-D_LIF_S*Diff_Slope_March_April-D_LIF_C*Diff_Curv_March_April;

disp(' ')
disp('Dur-based Dur/Conv-based Level/Slope  Level/Slope/Curv  Actual ')
disp('Return (%)  Return (%)    Return (%)  Return (%)   Return (%)')
disp([dPP_D*100,dPP_D_C*100, dPP_Factors*100,dPP_Factors_with_Curv*100, (P_LIF2-P_LIF1)./P_LIF1*100])

end





%%
if part2==1
disp('==================================================================')
disp('PART 2 - PREDICTABILITY OF EXCESS RETURNS                         ')
disp('==================================================================')


% reload all the data at annual frequency
DataB = readtable('FBYields_2024_SOLUTION.xlsx','Sheet','Annual','Range','A6:AE76');             

DataB = table2array(DataB);


DateB=round(DataB(:,1)/100); 
yields=DataB(:,2:6);
fwd=DataB(:,18:21);
RetB=DataB(:,26:29);
AveRetB=DataB(:,30);
CP=DataB(:,31);

BegDateB=round(DateB(1,1));
EndDateB=round(DateB(end,1));

%DatePlotB=Daten(BegDateB,EndDateB,length(DateB));
NDatesB=size(DateB,1);
DatePlotB=BegDateB+(EndDateB-BegDateB)*[0:NDatesB]/NDatesB; % make a vector of dates for the plot


% compute Level and Slope from part 1 using the same betas, but the whole
% dataset. 

YY=data(1:end,2:end);
TAll=length(YY);

% for each month, interpolate on the relevant horizon, to compute proper
% betas for the duration
yieldsAll=zeros(TAll,length(MatInt));
for ii=1:TAll
    yieldsAll(ii,:)=interp1(Mat',YY(ii,:),MatInt','PCHIP');
end

% level
dyAll=diff(yieldsAll);
SIGMA_All=cov(dyAll);
[V_All E_All]=eig(SIGMA_All);
E_All=diag(E_All);
mm=length(E_All);
z1All=dyAll*V_All(:,mm);
Level_All=cumsum(z1All);

%slope
z11All=[ones(TAll-1,1),z1All];
b1_All=inv(z11All'*z11All)*z11All'*dyAll;  % first component (note: first component is just the second row. The first is just the intercept)
e1All=dyAll-z11All*b1_All; % residuals
z2All=e1All*V_All(:,mm-1);
Slope_All=cumsum(z2All);

%curvature
z22All=[ones(TAll-1,1),z1All,z2All];
b2_All=inv(z22All'*z22All)*z22All'*dyAll;  % second component
e2All=dyAll-z22All*b2_All; % residuals
z3All=e2All*V_All(:,mm-2);
Curv_All=cumsum(z3All);

% redefine at annual frequency. Remember first data point is Jan 1953.
% Corresponds to element 8 in the vector 
Level_All=Level_All(8:12:end);
Slope_All=Slope_All(8:12:end);
Curv_All=Curv_All(8:12:end);

ccc=[1];
TABLE_FB=[];
TABLE_LevelSlope=[];
TABLE_CP=[];
TABLE_Fwds=[];
TABLE_PRED=[];

for jpred=1:4
        
        YY=RetB(2:end,jpred);
        % Fama Bliss
       XX=[ones(size(YY,1),1),fwd(1:end-1,jpred)-yields(1:end-1,1)]; % define predicting variable (the "X") 
       [BB,tBB,R2]=regression_35130(YY,XX);         % run the regression (codes in "regression_35130.m"
       TABLE_FB=[TABLE_FB;jpred+1,BB',tBB',R2];     % save result on a table
       PredFB = XX(end,:)*BB; % Prediction for next year
        
        % Level and Slope and Curvature
       XX=[ones(size(YY,1),1),Level_All(1:end-1),Slope_All(1:end-1),Curv_All(1:end-1)]; % define predicting variable (the "X") 
       [BB,tBB,R2]=regression_35130(YY,XX);         % run the regression (codes in "regression_35130.m"
       TABLE_LevelSlope=[TABLE_LevelSlope;jpred+1,BB',tBB',R2];     % save result on a table

       PredLSC = XX(end,:)*BB; % Prediction for next year

       % Cochrane Piazzesi
       XX=[ones(size(YY,1),1),CP(1:end-1)]; % define predicting variable (the "X") 
       [BB,tBB,R2]=regression_35130(YY,XX);         % run the regression (codes in "regression_35130.m"
       TABLE_CP=[TABLE_CP;jpred+1,BB',tBB',R2];     % save result on a table

       PredCP = XX(end,:)*BB; % Prediction for next year

       % FWDs
       XX=[ones(size(YY,1),1),yields(1:end-1,1),fwd(1:end-1,[2,4])]; % define predicting variable (the "X") 
       [BB,tBB,R2]=regression_35130(YY,XX);         % run the regression (codes in "regression_35130.m"
       TABLE_Fwds=[TABLE_Fwds;jpred+1,BB',tBB',R2];     % save result on a table
       PredFwds = XX(end,:)*BB; % Prediction for next year

        TABLE_PRED = [TABLE_PRED;jpred+1,[PredFB,PredCP,PredLSC,PredFwds]]; % Prediction for next year

end

disp('Fama Bliss Regressions')
disp('     Bond     alpha     beta     t(alpha)    t(beta)     R2')
disp(TABLE_FB)

disp('Cochrane-Piazzesi Regressions')
disp('     Bond     alpha     beta     t(alpha)    t(beta)     R2')
disp(TABLE_CP)

disp('PCA Regressions')
disp('     Bond     alpha    Level     Slope    Curvature   t(alpha)  t(Level)  t(Slope) t(Curvature) R2')
disp(TABLE_LevelSlope)

disp('Forward-based Regressions')
disp('     Bond     alpha   f(0,1)     f(2,3)     f(4,5)    t(alpha)  t(f(0,1)) t(f(2,3))  t(f(4,5))  R2')
disp(TABLE_Fwds)


disp('Prediction for next year')
disp('    Bond     Fama-Bliss  CP      PCA        Fwds')
disp(TABLE_PRED)

% FIGURES FAMA BLISS
ibond=4;
%FF=Predictability(RetB(:,ibond),fwd(:,ibond)-yields(:,1),1);
figure
[AX,H1,H2] =plotyy(DatePlotB(1:end-2),RetB(1:end-1,ibond),DatePlotB(1:end-2),fwd(1:end-1,ibond)-yields(1:end-1,1));
set(H1,'linewidth',2)
set(H2,'linewidth',2)
set(H1,'linestyle',':')
set(H2,'linestyle','-')
legend('lagged realized bond return','forward spread','location','northwest')
title('5-year Bond Return and 5-year Forward Spread')
%saveas(gcf,'figures/hw3_Ret_Fwd_TS','epsc')


figure
YY=RetB(2:end,ibond);
XX=[ones(size(YY,1),1),fwd(1:end-1,ibond)-yields(1:end-1,1)];
[BB,tBB,R2]=regression_35130(YY,XX);
plot(XX(1:end-1,2),YY(1:end-1),'*',XX(1:end-1,2),XX(1:end-1,:)*BB,'-k','linewidth',2);
ylabel('realized bond return'); xlabel('5-year forward spread')
legend('data','regression fit','location','southeast')
title('Realized 5-year Bond Return vs 5-year Forward Spread')
%saveas(gcf,'figures/hw3_Ret_Fwd_Scatter','epsc')


figure
plot(DatePlotB(2:end-2),YY(1:end-1),':',DatePlotB(2:end-2),XX(1:end-1,:)*BB,'linewidth',2);
legend('lagged realized bond return','predicted return','location','northwest')
title('5-year Bond Return and Predicted Return from 5-year Forward Spread')
%saveas(gcf,'figures/hw3_Ret_PredRet','epsc')



% FIGURES COCHRANE PIAZZESI


%FF=Predictability(RetB(:,ibond),CP,cc);
figure
[AX,H1,H2] =plotyy(DatePlotB(1:end-2),RetB(1:end-1,ibond),DatePlotB(1:end-2),CP(1:end-1));
set(H1,'linewidth',2)
set(H2,'linewidth',2)
set(H1,'linestyle',':')
set(H2,'linestyle','-')
legend('lagged realized bond return','CP factor','location','northwest')
title('5-year Bond Return and Cochrane - Piazzesi Factor')
%saveas(gcf,'figures/hw3_Ret_CP_TS','epsc')

figure
YY=RetB(2:end,ibond);
XX=[ones(size(YY,1),1),CP(1:end-1)];
[BB,tBB,R2]=regression_35130(YY,XX);
plot(XX(1:end-1,2),YY(1:end-1),'*',XX(1:end-1,2),XX(1:end-1,:)*BB,'-k','linewidth',2);
ylabel('realized bond return'); xlabel('CP factor')
legend('data','regression fit','location','southeast')
title('Realized 5-year Bond Return vs 5-year CP Factor')
%saveas(gcf,'figures/hw3_Ret_CP_Scatter','epsc')

figure
plot(DatePlotB(2:end-2),YY(1:end-1),':',DatePlotB(2:end-2),XX(1:end-1,:)*BB,'linewidth',2);
legend('lagged realized bond return','predicted return','location','northwest')
title('5-year Bond Return and Predicted Return from CP factor')
%saveas(gcf,'figures/hw3_Ret_PredRet_CP','epsc')



end







