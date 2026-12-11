function m = t22_min_rating(R, ok)
%T22_MIN_RATING  Smallest rating that passes AND above which every rating passes
%   (g2_ladder.minimum).  NaN if none.
m = NaN;
for k = 1:numel(R)
    if ok(k) && all(ok(k:end)), m = R(k); return; end
end
end
