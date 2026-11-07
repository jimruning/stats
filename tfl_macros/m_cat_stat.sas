/*******************************************************************************
 * Macro Name : m_cat_stat.sas
 * Purpose    : Idempotent categorical variable frequency/percentage summary
 *              n(xx.x%) and group comparison (Chi-Square, Fisher's Exact, or CMH).
 *              Safely handles single-level categories (e.g. 100% '无') and
 *              zero-count treatment arms.
 *******************************************************************************/
%macro m_cat_stat(dsin=, pop_where=1=1, var=, label=, trtvar=arm,
                  ctl_val='对照组', trt_val='试验组',
                  test=CHISQ, outds=work._cat_out);
    %local n_obs n_cat_lvls n_grp_lvls dsid vnum;

    /* [Idempotent Cleanup] */
    proc datasets lib=work nolist;
        delete _cat_in _cat_lvls _cat_grid _cat_freq _cat_chisq _cat_fish
               _cat_cmh _cat_pval _cat_pval_tmp _cat_wide;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_cat_stat] Dataset &dsin does not exist.;
        %return;
    %end;

    /* Auto-extract variable label if not provided */
    %if %sysevalf(%superq(label)=, boolean) %then %do;
        %let dsid = %sysfunc(open(&dsin));
        %if &dsid > 0 %then %do;
            %let vnum = %sysfunc(varnum(&dsid, &var));
            %if &vnum > 0 %then %let label = %qsysfunc(varlabel(&dsid, &vnum));
            %let dsid = %sysfunc(close(&dsid));
        %end;
        %if %sysevalf(%superq(label)=, boolean) %then %let label = &var;
    %end;

    data _cat_in;
        set &dsin;
        where (&pop_where) and &trtvar in (&ctl_val, &trt_val) and not missing(&var);
        length _grp_cd 8 _cat_val $100;
        _cat_val = strip(vvalue(&var));
        if &trtvar = &ctl_val then _grp_cd = 1;
        else if &trtvar = &trt_val then _grp_cd = 2;
        output;
        _grp_cd = 99;
        output;
    run;

    data _cat_pval;
        length row_ord 8 stat_str $20 p_str $15 method_str $20;
        row_ord = 1; stat_str = '.'; p_str = '.'; method_str = '';
    run;

    proc sql noprint;
        select count(*) into :n_obs trimmed from _cat_in;
    quit;

    %if &n_obs = 0 %then %do;
        data &outds;
            set _cat_pval;
            length var_label $80 stat_desc $40 COL_1 COL_2 COL_99 $50;
            var_label = symget('label');
            stat_desc = ''; COL_1 = '0(0.0%)'; COL_2 = '0(0.0%)'; COL_99 = '0(0.0%)';
        run;
        proc datasets lib=work nolist; delete _cat_in _cat_pval; quit;
        %return;
    %end;

    /* Check distinct levels before calling PROC FREQ to avoid single-level errors */
    proc sql noprint;
        select count(distinct _cat_val), count(distinct _grp_cd)
        into :n_cat_lvls trimmed, :n_grp_lvls trimmed
        from _cat_in
        where _grp_cd in (1, 2);
    quit;

    %if &n_cat_lvls >= 2 and &n_grp_lvls = 2 %then %do;
        ods output ChiSq=_cat_chisq FishersExact=_cat_fish CMH=_cat_cmh;
        proc freq data=_cat_in(where=(_grp_cd in (1, 2)));
            tables _cat_val * _grp_cd / chisq fisher cmh nocol nopercent;
        run;
        ods output close;

        %if %upcase(&test) = FISHER and %sysfunc(exist(work._cat_fish)) %then %do;
            data _cat_pval_tmp;
                set _cat_fish(where=(Name1='XP2_FISH'));
                length row_ord 8 stat_str $20 p_str $15 method_str $20;
                row_ord    = 1;
                stat_str   = '.';
                p_str      = ifc(nValue1 < 0.001, '<0.001', strip(put(nValue1, 8.3)));
                method_str = 'FISHER';
                keep row_ord stat_str p_str method_str;
            run;
            proc sql noprint; select count(*) into :n_obs trimmed from _cat_pval_tmp; quit;
            %if &n_obs > 0 %then %do;
                data _cat_pval; set _cat_pval_tmp(obs=1); run;
            %end;
        %end;
        %else %if %upcase(&test) = CMH and %sysfunc(exist(work._cat_cmh)) %then %do;
            data _cat_pval_tmp;
                set _cat_cmh(where=(AltHypothesis='Row Mean Scores Differ'));
                length row_ord 8 stat_str $20 p_str $15 method_str $20;
                row_ord    = 1;
                stat_str   = strip(put(Value, 8.3));
                p_str      = ifc(Prob < 0.001, '<0.001', strip(put(Prob, 8.3)));
                method_str = 'CMH';
                keep row_ord stat_str p_str method_str;
            run;
            proc sql noprint; select count(*) into :n_obs trimmed from _cat_pval_tmp; quit;
            %if &n_obs > 0 %then %do;
                data _cat_pval; set _cat_pval_tmp(obs=1); run;
            %end;
        %end;
        %else %if %sysfunc(exist(work._cat_chisq)) %then %do;
            data _cat_pval_tmp;
                set _cat_chisq(where=(Statistic='Chi-Square'));
                length row_ord 8 stat_str $20 p_str $15 method_str $20;
                row_ord    = 1;
                stat_str   = strip(put(Value, 8.3));
                p_str      = ifc(Prob < 0.001, '<0.001', strip(put(Prob, 8.3)));
                method_str = '卡方';
                keep row_ord stat_str p_str method_str;
            run;
            proc sql noprint; select count(*) into :n_obs trimmed from _cat_pval_tmp; quit;
            %if &n_obs > 0 %then %do;
                data _cat_pval; set _cat_pval_tmp(obs=1); run;
            %end;
        %end;
    %end;

    /* Complete grid across all category levels and fixed groups (1, 2, 99) */
    proc sql;
        create table _cat_lvls as select distinct _cat_val from _cat_in;
        create table _cat_grid as
        select a._cat_val, b._grp_cd
        from _cat_lvls a
        cross join (select 1 as _grp_cd from sashelp.class(obs=1)
                    union select 2 as _grp_cd from sashelp.class(obs=1)
                    union select 99 as _grp_cd from sashelp.class(obs=1)) b;

        create table _cat_freq as
        select g._cat_val, g._grp_cd, coalesce(c.cnt, 0) as cnt
        from _cat_grid g
        left join (select _cat_val, _grp_cd, count(*) as cnt from _cat_in group by _cat_val, _grp_cd) c
        on g._cat_val = c._cat_val and g._grp_cd = c._grp_cd
        order by g._cat_val, g._grp_cd;
    quit;

    data _cat_freq;
        set _cat_freq;
        length denom 8 val_str $50;
        if _grp_cd = 1 then denom = input(symget('N_CTL'), 8.);
        else if _grp_cd = 2 then denom = input(symget('N_TRT'), 8.);
        else denom = input(symget('N_TOT'), 8.);
        if denom > 0 then val_str = cats(put(cnt, 8.), '(', strip(put(cnt/denom*100, 8.1)), '%)');
        else val_str = cats(put(cnt, 8.), '(0.0%)');
    run;

    proc transpose data=_cat_freq out=_cat_wide(drop=_name_) prefix=COL_;
        by _cat_val;
        id _grp_cd;
        var val_str;
    run;

    data _cat_wide;
        set _cat_wide;
        length row_ord 8 stat_desc $40;
        row_ord   = _n_ + 1;
        stat_desc = cats(_cat_val, '(%)');
        drop _cat_val;
    run;

    data _cat_pval;
        set _cat_pval;
        length stat_desc $40 COL_1 COL_2 COL_99 $50;
        stat_desc = ''; COL_1 = ''; COL_2 = ''; COL_99 = '';
    run;

    data &outds;
        set _cat_pval _cat_wide;
        length var_label $80;
        var_label = ifc(row_ord=1, symget('label'), '');
        if row_ord > 1 then do;
            stat_str   = '.';
            p_str      = '.';
            method_str = '';
        end;
        label COL_1  = "对照组(N=&N_CTL)"
              COL_2  = "试验组(N=&N_TRT)"
              COL_99 = "合计(N=&N_TOT)";
    run;

    proc datasets lib=work nolist;
        delete _cat_in _cat_lvls _cat_grid _cat_freq _cat_chisq _cat_fish
               _cat_cmh _cat_pval _cat_pval_tmp _cat_wide;
    quit;
%mend m_cat_stat;
