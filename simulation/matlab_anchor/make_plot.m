function make_plot(traces, results)
%MAKE_PLOT  Validation figure: MATLAB anchor vs ANDES v12 reference.
%
%   Layout is 3 rows (one per SMR) x 2 columns:
%       left   frequency trajectory, both tools overlaid
%       right  residual (MATLAB - ANDES) against the +-0.100 Hz tolerance
%
%   Colour encodes the TOOL and nothing else; the SMR is encoded by row
%   position, so no hue ever means two different things in this figure.
%   The two tools also differ in line style, so the series are separable
%   without colour (print, greyscale, colour-vision deficiency).
%
%   Written with base plotting only -- no toolboxes -- and works in both
%   MATLAB and Octave.

    C_ANDES  = [ 42 120 214] / 255;   % #2a78d6
    C_MATLAB = [235 104  52] / 255;   % #eb6834
    C_TEXT   = [ 11  11  11] / 255;
    C_MUTED  = [ 82  81  78] / 255;
    C_GRID   = [225 225 222] / 255;
    C_BAND   = [237 237 234] / 255;

    TOL   = 0.100;      % Hz, declared nadir tolerance
    XLIM  = [9.5, 30];
    YLIM  = [59.44, 60.06];

    % Probe the graphics stack before doing any work.  A headless session
    % with no working text renderer (some Linux Octave builds) should skip
    % the figure with a warning rather than kill the run -- the numerical
    % results and the exported CSVs are the deliverable; the figure is a
    % convenience.
    try
        probe = figure('visible', 'off');
        axes('parent', probe);
        close(probe);
    catch err
        warning('make_plot:noGraphics', ...
                ['Graphics unavailable (%s).  Skipping the figure -- use ' ...
                 'matlab_anchor_traces_*.csv to plot elsewhere.'], ...
                err.message);
        return;
    end

    fig = figure('Color', 'w', 'Position', [100, 100, 1180, 900]);

    n = numel(traces);
    for i = 1:n
        tr = traces(i);
        r  = results(i);

        % ---------- left: trajectories ----------------------------
        ax = subplot(n, 2, 2*i - 1);
        hold on; box off;

        hA = plot(tr.ta, tr.fa, '-',  'Color', C_ANDES,  'LineWidth', 2.0);
        hM = plot(tr.t,  tr.f,  '--', 'Color', C_MATLAB, 'LineWidth', 2.0);

        % nadir markers
        plot(r.tnadir_andes  + 10, r.nadir_andes,  'o', ...
             'MarkerSize', 8, 'MarkerFaceColor', C_ANDES, ...
             'MarkerEdgeColor', 'w', 'LineWidth', 1.2);
        plot(r.tnadir_matlab + 10, r.nadir_matlab, 'o', ...
             'MarkerSize', 8, 'MarkerFaceColor', C_MATLAB, ...
             'MarkerEdgeColor', 'w', 'LineWidth', 1.2);

        set(ax, 'XColor', C_MUTED, 'YColor', C_MUTED, ...
                'GridColor', C_GRID, 'FontSize', 9);
        grid on;
        xlim(XLIM);
        % Shared y-scale across the three rows: these are small multiples,
        % and an auto-scaled row would hide the fact that BWRX-300 dips
        % ~100 mHz deeper than the other two.
        ylim(YLIM);
        ylabel('frequency  [Hz]', 'Color', C_MUTED, 'FontSize', 9);
        title(sprintf('%s', short_label(tr.label)), ...
              'Color', C_TEXT, 'FontSize', 10, 'FontWeight', 'bold');
        if i == n
            xlabel('time  [s]', 'Color', C_MUTED, 'FontSize', 9);
        end
        if i == 1
            lg = legend([hA, hM], {'ANDES v12 (9-bus)', 'MATLAB SFR anchor'}, ...
                        'Location', 'northeast');
            set(lg, 'FontSize', 9, 'TextColor', C_TEXT);
            legend boxoff;
        end

        % annotate the nadir gap -- the number this figure exists to show
        text(XLIM(1) + 0.30*diff(XLIM), ...
             YLIM(1) + 0.06*diff(YLIM), ...
             sprintf('nadir  ANDES %.3f  |  MATLAB %.3f  |  \\Delta %.0f mHz', ...
                     r.nadir_andes, r.nadir_matlab, 1000*r.err_nadir), ...
             'Color', C_MUTED, 'FontSize', 8.5);

        % ---------- right: residual -------------------------------
        ax2 = subplot(n, 2, 2*i);
        hold on; box off;

        % tolerance band drawn first so the trace sits on top of it
        fill([XLIM(1), XLIM(2), XLIM(2), XLIM(1)], ...
             [-TOL, -TOL, TOL, TOL], C_BAND, 'EdgeColor', 'none');

        fi = interp1(tr.t, tr.f, tr.ta, 'linear');
        ok = isfinite(fi);
        plot(tr.ta(ok), fi(ok) - tr.fa(ok), '-', ...
             'Color', C_MATLAB, 'LineWidth', 2.0);
        plot(XLIM, [0, 0], '-', 'Color', C_GRID, 'LineWidth', 1.0);

        set(ax2, 'XColor', C_MUTED, 'YColor', C_MUTED, ...
                 'GridColor', C_GRID, 'FontSize', 9);
        grid on;
        xlim(XLIM);
        ylim([-0.16, 0.16]);
        ylabel('MATLAB - ANDES  [Hz]', 'Color', C_MUTED, 'FontSize', 9);
        title('residual vs \pm100 mHz tolerance', ...
              'Color', C_TEXT, 'FontSize', 10, 'FontWeight', 'normal');
        if i == n
            xlabel('time  [s]', 'Color', C_MUTED, 'FontSize', 9);
        end
    end

    try
        print(fig, '-dpng', '-r150', 'matlab_anchor_validation.png');
        fprintf('wrote matlab_anchor_validation.png\n');
    catch err
        warning('make_plot:print', 'Could not save figure: %s', err.message);
    end
end


function s = short_label(lab)
%SHORT_LABEL  Trim the catalogue label to something that fits a title.
    k = strfind(lab, '[');
    if isempty(k)
        s = lab;
    else
        s = lab;
    end
end
