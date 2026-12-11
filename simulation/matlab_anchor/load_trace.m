function A = load_trace(fname)
%LOAD_TRACE  Read a two-column CSV (header row + numeric data).
%
%   Works in both MATLAB and Octave.  MATLAB's READMATRIX is used when
%   available; Octave falls back to DLMREAD skipping one header row.

    if exist(fname, 'file') ~= 2
        error('load_trace:missing', ...
              ['Reference trace "%s" not found.  It ships next to these ' ...
               '.m files in andes_ref/.'], fname);
    end

    if exist('readmatrix') > 0            %#ok<EXIST>   MATLAB R2019a+
        A = readmatrix(fname);
    else
        A = dlmread(fname, ',', 1, 0);    % Octave: skip 1 header row
    end

    A = A(all(isfinite(A), 2), :);
    if size(A, 2) < 2
        error('load_trace:shape', 'Expected 2 columns in %s.', fname);
    end
end
