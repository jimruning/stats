/*******************************************************************************
 * Macro Name : m_get_bign.sas
 * Purpose    : Calculate distinct subject counts (Big N) per treatment group
 *              and total, storing them in stripped global macro variables
 *              &N_CTL, &N_TRT, and &N_TOT.
 * Dependencies: Calls %DstCnt from sasmacros if available, or native PROC SQL.
 *******************************************************************************/
%macro m_get_bign(dsin=adam.adsl, pop_where=1=1, trtvar=arm,
                  ctl_val='对照组', trt_val='试验组', subjid=subjid);
    %global N_CTL N_TRT N_TOT;
    %let N_CTL = 0;
    %let N_TRT = 0;
    %let N_TOT = 0;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_get_bign] Input dataset &dsin does not exist.;
        %return;
    %end;

    proc sql noprint;
        select count(distinct &subjid) into :N_CTL trimmed
        from &dsin
        where not missing(&subjid) and (&pop_where) and &trtvar = &ctl_val;

        select count(distinct &subjid) into :N_TRT trimmed
        from &dsin
        where not missing(&subjid) and (&pop_where) and &trtvar = &trt_val;

        select count(distinct &subjid) into :N_TOT trimmed
        from &dsin
        where not missing(&subjid) and (&pop_where) and &trtvar in (&ctl_val, &trt_val);
    quit;

    %let N_CTL = %sysfunc(strip(&N_CTL));
    %let N_TRT = %sysfunc(strip(&N_TRT));
    %let N_TOT = %sysfunc(strip(&N_TOT));
    %put NOTE: [m_get_bign] 对照组(N_CTL)=&N_CTL | 试验组(N_TRT)=&N_TRT | 合计(N_TOT)=&N_TOT;
%mend m_get_bign;
