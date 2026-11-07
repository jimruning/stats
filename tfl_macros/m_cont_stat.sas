/*******************************************************************************
 * Macro Name : m_cont_stat.sas
 * Purpose    : Idempotent descriptive statistics (N, NMISS, Mean, SD, Median,
 *              Q1-Q3, Min-Max) and group comparison (t-test with Satterthwaite
 *              auto-selection, Wilcoxon rank-sum test, or ANOVA) for continuous
 *              variables.
 *******************************************************************************/
%macro m_cont_stat(dsin=, pop_where=1=1, var=, label=, trtvar=arm,
                   ctl_val='对照组', trt_val='试验组',
                   test=TTEST, dec=2, outds=work._cont_out);
    %local fmt_m fmt_sd n_obs n_valid dsid vnum;
    %let fmt_m  = %eval(8).&dec;
    %let fmt_sd = %eval(8).%eval(&dec);

    /* [Idempotent Cleanup] Remove any leftover temporary work tables */
    proc datasets lib=work nolist;
        delete _cont_in _cont_frame _cont_stats _cont_ttest _cont_eq
               _cont_wilcox _cont_anova _cont_pval _cont_pval_tmp
               _cont_rows _cont_wide;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_cont_stat] Dataset &dsin does not exist.;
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

    /* Map treatment groups to fixed numeric codes (1=Control, 2=Treatment, 99=Total) */
    data _cont_in;
        set &dsin;
        where (&pop_where) and &trtvar in (&ctl_val, &trt_val);
        length _grp_cd 8;
        if &trtvar = &ctl_val then _grp_cd = 1;
        else if &trtvar = &trt_val then _grp_cd = 2;
        output;
        _grp_cd = 99;
        output;
    run;

    /* Default 1-row p-value table to guarantee header row integrity */
    data _cont_pval;
        length row_ord 8 stat_str $20 p_str $15 method_str $20;
        row_ord = 1; stat_str = '.'; p_str = '.'; method_str = '';
    run;

    proc sql noprint;
        select count(*) into :n_obs trimmed from _cont_in;
    quit;

    %if &n_obs = 0 %then %do;
        %put WARNING: [m_cont_stat] No observations in &dsin for (&pop_where).;
        data &outds;
            set _cont_pval;
            length var_label $80 stat_desc $40 COL_1 COL_2 COL_99 $50;
            var_label = symget('label');
            stat_desc = ''; COL_1 = '.'; COL_2 = '.'; COL_99 = '.';
        run;
        proc datasets lib=work nolist; delete _cont_in _cont_pval; quit;
        %return;
    %end;

    proc means data=_cont_in n nmiss mean std median q1 q3 min max noprint;
        class _grp_cd;
        var &var;
        output out=_cont_stats(where=(_type_=1))
               n=n nmiss=nmiss mean=mean std=std median=median q1=q1 q3=q3 min=min max=max;
    run;

    proc sql noprint;
        select count(*) into :n_valid trimmed
        from _cont_stats
        where _grp_cd in (1, 2) and n > 0;
    quit;

    %if &n_valid = 2 %then %do;
        %if %upcase(&test) = TTEST %then %do;
            ods output TTests=_cont_ttest Equality=_cont_eq;
            proc ttest data=_cont_in(where=(_grp_cd in (1, 2)));
                class _grp_cd;
                var &var;
            run;
            ods output close;

            %if %sysfunc(exist(work._cont_ttest)) %then %do;
                data _cont_pval_tmp;
                    merge _cont_ttest(where=(variances='Equal')   rename=(tValue=t_eq Probt=p_eq))
                          _cont_ttest(where=(variances='Unequal') rename=(tValue=t_un Probt=p_un))
                          %if %sysfunc(exist(work._cont_eq)) %then _cont_eq(keep=ProbF); ;
                    length row_ord 8 stat_str $20 p_str $15 method_str $20;
                    row_ord = 1;
                    if not missing(ProbF) and ProbF < 0.05 then do;
                        stat_str = ifc(missing(t_un), '.', strip(put(abs(t_un), 8.3)));
                        p_str    = ifc(missing(p_un), '.', ifc(p_un < 0.001, '<0.001', strip(put(p_un, 8.3))));
                    end;
                    else do;
                        stat_str = ifc(missing(t_eq), '.', strip(put(abs(t_eq), 8.3)));
                        p_str    = ifc(missing(p_eq), '.', ifc(p_eq < 0.001, '<0.001', strip(put(p_eq, 8.3))));
                    end;
                    method_str = 't检验';
                    keep row_ord stat_str p_str method_str;
                run;
                proc sql noprint;
                    select count(*) into :n_obs trimmed from _cont_pval_tmp;
                quit;
                %if &n_obs > 0 %then %do;
                    data _cont_pval; set _cont_pval_tmp(obs=1); run;
                %end;
            %end;
        %end;
        %else %if %upcase(&test) = WILCOXON %then %do;
            proc npar1way data=_cont_in(where=(_grp_cd in (1, 2))) wilcoxon noprint;
                class _grp_cd;
                var &var;
                output out=_cont_wilcox wilcoxon;
            run;

            %if %sysfunc(exist(work._cont_wilcox)) %then %do;
                proc sql noprint;
                    select count(*) into :n_obs trimmed from _cont_wilcox;
                quit;
                %if &n_obs > 0 %then %do;
                    data _cont_pval;
                        set _cont_wilcox(obs=1);
                        length row_ord 8 stat_str $20 p_str $15 method_str $20;
                        row_ord    = 1;
                        stat_str   = ifc(missing(Z_WIL), '.', strip(put(abs(Z_WIL), 8.3)));
                        p_str      = ifc(missing(P2_WIL), '.', ifc(P2_WIL < 0.001, '<0.001', strip(put(P2_WIL, 8.3))));
                        method_str = '秩和检验';
                        keep row_ord stat_str p_str method_str;
                    run;
                %end;
            %end;
        %end;
        %else %if %upcase(&test) = ANOVA %then %do;
            ods output ModelANOVA=_cont_anova;
            proc glm data=_cont_in(where=(_grp_cd in (1, 2)));
                class _grp_cd;
                model &var = _grp_cd;
            run;
            quit;
            ods output close;

            %if %sysfunc(exist(work._cont_anova)) %then %do;
                data _cont_pval_tmp;
                    set _cont_anova(where=(HypothesisType=3));
                    length row_ord 8 stat_str $20 p_str $15 method_str $20;
                    row_ord    = 1;
                    stat_str   = ifc(missing(FValue), '.', strip(put(FValue, 8.3)));
                    p_str      = ifc(missing(ProbF), '.', ifc(ProbF < 0.001, '<0.001', strip(put(ProbF, 8.3))));
                    method_str = '方差分析';
                    keep row_ord stat_str p_str method_str;
                run;
                proc sql noprint;
                    select count(*) into :n_obs trimmed from _cont_pval_tmp;
                quit;
                %if &n_obs > 0 %then %do;
                    data _cont_pval; set _cont_pval_tmp(obs=1); run;
                %end;
            %end;
        %end;
    %end;

    /* Complete group frame (1, 2, 99) so COL_1, COL_2, COL_99 always exist */
    data _cont_frame;
        do _grp_cd = 1, 2, 99; output; end;
    run;
    proc sort data=_cont_stats; by _grp_cd; run;
    data _cont_stats;
        merge _cont_frame(in=a) _cont_stats(in=b);
        by _grp_cd;
        if not b then do; n=0; nmiss=0; end;
    run;

    data _cont_rows;
        set _cont_stats;
        length row_ord 8 stat_desc $40 val_str $50;
        row_ord=1; stat_desc='';             val_str=''; output;
        row_ord=2; stat_desc='N(NMISS)';     val_str=cats(put(n,8.), '(', put(nmiss,8.), ')'); output;
        if n > 0 then do;
            row_ord=3; stat_desc='平均数(标准差)'; val_str=cats(put(mean,&fmt_m), '(', strip(put(std,&fmt_sd)), ')'); output;
            row_ord=4; stat_desc='P25--P75';     val_str=cats(put(q1,&fmt_m), '--', strip(put(q3,&fmt_m))); output;
            row_ord=5; stat_desc='中位数';        val_str=strip(put(median,&fmt_m)); output;
            row_ord=6; stat_desc='最小--最大值';  val_str=cats(put(min,&fmt_m), '--', strip(put(max,&fmt_m))); output;
        end;
        else do;
            row_ord=3; stat_desc='平均数(标准差)'; val_str='.'; output;
            row_ord=4; stat_desc='P25--P75';     val_str='.'; output;
            row_ord=5; stat_desc='中位数';        val_str='.'; output;
            row_ord=6; stat_desc='最小--最大值';  val_str='.'; output;
        end;
    run;

    proc sort data=_cont_rows; by row_ord stat_desc _grp_cd; run;
    proc transpose data=_cont_rows out=_cont_wide(drop=_name_) prefix=COL_;
        by row_ord stat_desc;
        id _grp_cd;
        var val_str;
    run;

    data &outds;
        merge _cont_wide _cont_pval;
        by row_ord;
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
        delete _cont_in _cont_frame _cont_stats _cont_ttest _cont_eq
               _cont_wilcox _cont_anova _cont_pval _cont_pval_tmp
               _cont_rows _cont_wide;
    quit;
%mend m_cont_stat;
