function tripped = ufls_trips(t, f, pickup_hz, delay_s)
%UFLS_TRIPS  Would an under-frequency load-shed stage operate?
%
%   TRIPPED = UFLS_TRIPS(T, F, PICKUP_HZ, DELAY_S) returns true if the
%   frequency stays continuously below PICKUP_HZ for at least DELAY_S,
%   which is the definite-time characteristic used by the NERC PRC-006
%   style scheme in andes_v12.UFLS_STAGES.
%
%   This is the binary decision the whole S7 study turns on, so the two
%   tools are required to agree on it exactly -- not within a tolerance.

    tripped = false;
    below = f < pickup_hz;
    if ~any(below), return; end

    k = 1;
    n = numel(t);
    while k <= n
        if below(k)
            j = k;
            while j < n && below(j + 1)
                j = j + 1;
            end
            if (t(j) - t(k)) >= delay_s
                tripped = true;
                return;
            end
            k = j + 1;
        else
            k = k + 1;
        end
    end
end
