function [fp, how] = t22_live_fingerprint(here, given)
%T22_LIVE_FINGERPRINT  Physics fingerprint of the model this run should verify.
%   GIVEN (non-empty) wins.  Otherwise, if this folder is
%   Current V13/matlab_anchor/team22_matlab_verification, ask Python for
%   v13_full_pipeline.physics_fingerprint() -- the same stamp every ladder rung
%   and run record carries (FP-24).
fp = '';  how = '';
if ~isempty(given), fp = given; how = 'given'; return; end
root = fileparts(fileparts(here));
if ~exist(fullfile(root, 'v13_full_pipeline.py'), 'file')
    how = 'not inside Current V13; pass ''ExpectedFingerprint''';
    return
end
code = 'import sys,warnings,logging;warnings.filterwarnings(''ignore'');logging.disable(50);import v13_full_pipeline as P;print(\"FP=\"+P.physics_fingerprint())';
if ispc, cdcmd = sprintf('cd /d "%s" && ', root); else, cdcmd = sprintf('cd "%s" && ', root); end
for exe = {'python', 'python3', 'py'}
    [st, out] = system([cdcmd exe{1} ' -c "' code '"']);
    tok = regexp(out, 'FP=([0-9a-f]{10})', 'tokens', 'once');
    if st == 0 && ~isempty(tok)
        fp = tok{1};  how = ['from ' exe{1}];  return
    end
end
how = 'Python with ANDES not found on the path; pass ''ExpectedFingerprint''';
end
