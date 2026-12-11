function t22_write_csv(file, resA, resB, meta, fp_state)
%T22_WRITE_CSV  One row per compared quantity.
fid = fopen(file, 'w');
fprintf(fid, '# Team 22 MATLAB verification v2; reference physics %s (%s), generated %s\n', ...
    meta.physics_fp, fp_state, meta.generated);
fprintf(fid, 'part,point,rating_mw,quantity,matlab,andes,error,scored,pass\n');
for i = 1:numel(resA)
    r = resA(i);
    fprintf(fid, 'A,%s,,nadir_hz,%.5f,%.5f,%.5f,1,%d\n', r.case, r.m.nadir, r.a.nadir, r.m.nadir - r.a.nadir, r.pass);
    fprintf(fid, 'A,%s,,rocof_hz_s,%.5f,%.5f,%.5f,1,%d\n', r.case, r.m.rocof, r.a.rocof_r8, r.m.rocof - r.a.rocof_r8, r.pass);
    fprintf(fid, 'A,%s,,settle_hz,%.5f,%.5f,%.5f,1,%d\n', r.case, r.m.settle, r.a.settle, r.m.settle - r.a.settle, r.pass);
end
for k = 1:numel(resB)
    r = resB(k);
    for j = 1:numel(r.R)
        fprintf(fid, 'B,%s,%g,nadir_hz,%.5f,%.5f,%.5f,%d,%d\n', r.key, r.R(j), r.nadM(j), r.A.nadir(j), ...
            r.en(j), r.scored(j), r.scored(j) && abs(r.en(j)) <= 0.025);
        fprintf(fid, 'B,%s,%g,peak_pu,%.5f,%.5f,%.5f,%d,%d\n', r.key, r.R(j), r.pkM(j), r.A.peak_pu(j), ...
            r.pkM(j) - r.A.peak_pu(j), ~isnan(r.ep(j)), ~isnan(r.ep(j)) && abs(r.ep(j)) <= 5);
        fprintf(fid, 'B,%s,%g,verdict,%d,%d,,1,%d\n', r.key, r.R(j), r.okM(j), r.okA(j), r.agree(j));
    end
    fprintf(fid, 'B,%s,,crossing_mw,%g,%g,%g,1,%d\n', r.key, r.crossM, r.crossA, r.crossM - r.crossA, r.gate);
    fprintf(fid, 'B,%s,,published_minimum_mw,,%g,,0,\n', r.key, r.pubA);
end
fclose(fid);
fprintf('wrote %s\n', file);
end
