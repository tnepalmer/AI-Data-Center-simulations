function st = t22_storage(P, dev, N)
%T22_STORAGE  One grid-following storage plant: REPCA1 -> REECA1 -> REGCA1.
%   Units MW.  Droop on the device base: dev.droop_ddn per pu frequency.
st.rated = dev.rated * ones(1, N);
st.ddn = dev.droop_ddn * dev.rated * ones(1, N);       % MW per pu frequency
st.femax = P.femax * P.BASE * ones(1, N);               % REPCA1 power-error clamp, MW
st.pmax = 1.0 * dev.rated * ones(1, N);                 % REECA1 PMAX (Imax >= 1 at V ~ 1)
end
