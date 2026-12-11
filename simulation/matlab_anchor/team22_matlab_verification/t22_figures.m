function t22_figures(outdir, resA, RA, resB, ref)
%T22_FIGURES  Three figures, saved as PNG in OUTDIR.
cA = [0.15 0.15 0.15];  cM = [0.80 0.20 0.15];  g = [0.5 0.5 0.5];

% ---- 1: Part A overlays ----
f1 = figure('Name', 'Part A -- +50 MW step', 'Color', 'w', 'Position', [40 40 1150 360]);
for i = 1:numel(resA)
    subplot(1, numel(resA), i);  a = resA(i).a;
    plot(a.t, a.f, '-', 'Color', cA, 'LineWidth', 1.6); hold on;
    plot(RA.t, RA.f(:, i), '--', 'Color', cM, 'LineWidth', 1.4);
    hline(59.3, g);  xlim([9 30]);  ylim([59.3 60.05]);  grid on;
    title(sprintf('%s  (\\Delta nadir %+.0f mHz)', resA(i).case, 1000 * (resA(i).m.nadir - a.nadir)));
    xlabel('time [s]');  if i == 1, ylabel('island frequency, GPU bus [Hz]'); end
    if i == numel(resA), legend('ANDES', 'MATLAB', 'UFLS S1', 'Location', 'southeast'); end
end
print(f1, fullfile(outdir, 'team22_partA_step.png'), '-dpng', '-r150');

% ---- 2: the 18 ladders ----
f2 = figure('Name', 'Part B -- 18 ladders', 'Color', 'w', 'Position', [40 420 1500 720]);
reactors = {'bwrx300', 'natrium', 'nuscale'};  halls = 6:11;
for kk = 1:numel(resB)
    r = resB(kk);
    i = find(strcmp(reactors, r.A.smr));  j = find(halls == r.A.halls);
    subplot(3, 6, (i - 1) * 6 + j);
    ok = ~isnan(r.A.nadir(:)');
    plot(r.R(ok), r.A.nadir(ok), 'o', 'Color', cA, 'MarkerFaceColor', cA, 'MarkerSize', 4); hold on;
    plot(r.R, r.nadM, '-', 'Color', cM, 'LineWidth', 1.3);
    hline(59.3, g);  grid on;  ylim([58.8 59.9]);  xlim([0 400]);
    if ~isnan(r.crossA), plot(r.crossA * [1 1], [58.8 59.9], ':', 'Color', cA); end
    title(sprintf('%s %dh: %g / %g MW', r.A.smr, r.A.halls, r.crossM, r.crossA), 'FontSize', 8);
    if j == 1, ylabel('nadir [Hz]'); end
    if i == 3, xlabel('inverter [MW]'); end
end
print(f2, fullfile(outdir, 'team22_partB_ladders.png'), '-dpng', '-r150');

% ---- 3: traces ----
tk = fieldnames(ref.partB_traces);
f3 = figure('Name', 'Part B -- traces', 'Color', 'w', 'Position', [80 80 1300 380 * ceil(numel(tk) / 4)]);
for n = 1:numel(tk)
    a = ref.partB_traces.(tk{n});
    us = find(tk{n} == '_');
    key = tk{n}(1:us(end) - 1);  mw = str2double(tk{n}(us(end) + 1:end));
    kk = find(strcmp({resB.key}, key));
    subplot(ceil(numel(tk) / 4), 4, n);
    plot(a.t - 10, a.f, '-', 'Color', cA, 'LineWidth', 1.5); hold on;
    if ~isempty(kk)
        S = resB(kk).sim;  c = find(resB(kk).R == mw);
        if ~isempty(c), plot(S.t - 10, S.f(:, c), '--', 'Color', cM, 'LineWidth', 1.3); end
    end
    xlim([-0.2 6]);  hline(59.3, g);  grid on;
    title(strrep(tk{n}, '_', ' '));  xlabel('s after trip');
    if n == 1, ylabel('Hz'); legend('ANDES', 'MATLAB', 'Location', 'southeast'); end
end
print(f3, fullfile(outdir, 'team22_partB_traces.png'), '-dpng', '-r150');
fprintf('saved 3 figures in %s\n', outdir);
end

function hline(y, c)
xl = xlim;  plot(xl, [y y], ':', 'Color', c, 'LineWidth', 1.1);  xlim(xl);
end
