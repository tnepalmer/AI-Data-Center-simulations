function s = bool_str(b)
%BOOL_STR  'yes' / 'no' for printing logical flags.
    if b
        s = 'yes';
    else
        s = 'no';
    end
end
