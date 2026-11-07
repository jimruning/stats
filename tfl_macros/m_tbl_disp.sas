/*******************************************************************************
 * Macro Name : m_tbl_disp.sas
 * Purpose    : Idempotent subject disposition, analysis population counts
 *              (FAS/PPS/SS/ITT), by-site enrollment summary, and dropout comparison.
 *              Fixes character truncation and INSERT INTO duplication issues.
 *******************************************************************************/
%macro m_tbl_disp(dsin=adam.adsl, site_var=site, trtvar=arm,
                  ctl_val='对照组', trt_val='试验组', subjid=subjid,
                  fas_var=fas, pps_var=pps, ss_var=ss,
                  drop_var=, outds=work._disp_out);
    proc datasets lib=work nolist;
        delete _disp_in _disp_site _disp_tot _disp_drop;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_tbl_disp] Dataset &dsin does not exist.;
        %return;
    %end;

    %m_get_bign(dsin=&dsin, pop_where=1=1, trtvar=&trtvar,
                ctl_val=&ctl_val, trt_val=&trt_val, subjid=&subjid);

    data _disp_in;
        set &dsin;
        length site_disp $60;
        site_disp = strip(vvalue(&site_var));
        if missing(site_disp) then site_disp = '未填';
    run;

    proc sql;
        create table _disp_site as
        select 1 as sec_ord, site_disp,
               sum(case when &trtvar=&ctl_val and &fas_var=1 then 1 else 0 end) as fas_ctl,
               sum(case when &trtvar=&trt_val and &fas_var=1 then 1 else 0 end) as fas_trt,
               sum(case when &trtvar=&ctl_val and &pps_var=1 then 1 else 0 end) as pps_ctl,
               sum(case when &trtvar=&trt_val and &pps_var=1 then 1 else 0 end) as pps_trt,
               sum(case when &trtvar=&ctl_val and &ss_var=1  then 1 else 0 end) as ss_ctl,
               sum(case when &trtvar=&trt_val and &ss_var=1  then 1 else 0 end) as ss_trt
        from _disp_in
        group by site_disp
        union all
        select 2 as sec_ord, '合计' as site_disp length=60,
               sum(case when &trtvar=&ctl_val and &fas_var=1 then 1 else 0 end) as fas_ctl,
               sum(case when &trtvar=&trt_val and &fas_var=1 then 1 else 0 end) as fas_trt,
               sum(case when &trtvar=&ctl_val and &pps_var=1 then 1 else 0 end) as pps_ctl,
               sum(case when &trtvar=&trt_val and &pps_var=1 then 1 else 0 end) as pps_trt,
               sum(case when &trtvar=&ctl_val and &ss_var=1  then 1 else 0 end) as ss_ctl,
               sum(case when &trtvar=&trt_val and &ss_var=1  then 1 else 0 end) as ss_trt
        from _disp_in
        order by sec_ord, site_disp;
    quit;

    data &outds;
        set _disp_site;
    run;

    %if %sysevalf(%superq(drop_var) ne, boolean) %then %do;
        %m_cat_stat(dsin=&dsin, pop_where=1=1, var=&drop_var, label=脱落/剔除情况,
                    trtvar=&trtvar, ctl_val=&ctl_val, trt_val=&trt_val,
                    test=FISHER, outds=&outds._drop);
    %end;

    proc datasets lib=work nolist;
        delete _disp_in _disp_site;
    quit;
%mend m_tbl_disp;
