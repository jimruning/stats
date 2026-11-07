/*******************************************************************************
 * Macro Name : m_eff_rate_cmh.sas
 * Purpose    : Primary/Secondary binary responder rate analysis:
 *              - Enforces row/column ordering so RiskDiff is ALWAYS
 *                (Treatment Responder Rate - Control Responder Rate)
 *              - 95% Wald / Exact Confidence Interval & Non-Inferiority check
 *              - Site-stratified CMH test & Breslow-Day homogeneity test
 *******************************************************************************/
%macro m_eff_rate_cmh(dsin=adam.adgs, pop_where=fas=1, visit_where=1=1,
                      resp_var=efp, resp_pos=1, site_var=site,
                      trtvar=arm, ctl_val='对照组', trt_val='试验组',
                      ni_margin=-0.10, outds=work._eff_cmh_out);
    %local n_obs n_sites;

    proc datasets lib=work nolist;
        delete _eff_in _eff_freq _eff_rd _eff_fish _eff_cmh _eff_bd;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_eff_rate_cmh] Dataset &dsin does not exist.;
        %return;
    %end;

    /* Map Treatment=1 (Row 1), Control=2 (Row 2); Responder=1 (Col 1), Non-responder=2 (Col 2)
       so PROC FREQ RiskDiffCol1 ALWAYS computes (Treatment - Control) responder rate! */
    data _eff_in;
        set &dsin;
        where (&pop_where) and (&visit_where) and &trtvar in (&ctl_val, &trt_val) and not missing(&resp_var);
        length _trt_ord 8 _resp_ord 8;
        if &trtvar = &trt_val then _trt_ord = 1;
        else if &trtvar = &ctl_val then _trt_ord = 2;

        if &resp_var = &resp_pos then _resp_ord = 1;
        else _resp_ord = 2;
    run;

    proc sql noprint;
        select count(*) into :n_obs trimmed from _eff_in;
    quit;

    %if &n_obs = 0 %then %do;
        %put WARNING: [m_eff_rate_cmh] No valid observations found.;
        data &outds;
            length item $60 val_str $80;
            item = '无有效数据'; val_str = '.';
        run;
        proc datasets lib=work nolist; delete _eff_in; quit;
        %return;
    %end;

    ods output RiskDiffCol1=_eff_rd FishersExact=_eff_fish;
    proc freq data=_eff_in order=internal;
        tables _trt_ord * _resp_ord / riskdiff(cl=(wald exact)) chisq fisher;
    run;
    ods output close;

    /* Stratified CMH and Breslow-Day test if site_var is specified */
    %if %sysevalf(%superq(site_var) ne, boolean) %then %do;
        proc sql noprint;
            select count(distinct &site_var) into :n_sites trimmed from _eff_in;
        quit;
        %if &n_sites >= 2 %then %do;
            ods output CMH=_eff_cmh BreslowDayTest=_eff_bd;
            proc freq data=_eff_in order=internal;
                tables &site_var * _trt_ord * _resp_ord / cmh bdt riskdiff(common);
            run;
            ods output close;
        %end;
    %end;

    /* Assemble summary dataset */
    data &outds;
        length metric $60 risk_est 8 lower_cl 8 upper_cl 8 p_val 8 conclusion $60;
        %if %sysfunc(exist(work._eff_rd)) %then %do;
            set _eff_rd;
            if Row = 'Row 1' then metric = '试验组有效率';
            else if Row = 'Row 2' then metric = '对照组有效率';
            else if Row = 'Difference' then do;
                metric   = '率差 (试验组 - 对照组)';
                if LowerCL >= &ni_margin then conclusion = '非劣效成立 (LowerCL >= Margin)';
                else conclusion = '非劣效不成立';
            end;
            risk_est = Risk;
            lower_cl = LowerCL;
            upper_cl = UpperCL;
            output;
        %end;
        keep metric risk_est lower_cl upper_cl conclusion;
    run;

    proc datasets lib=work nolist;
        delete _eff_in _eff_freq _eff_rd _eff_fish _eff_cmh _eff_bd;
    quit;
%mend m_eff_rate_cmh;
