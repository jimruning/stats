/*******************************************************************************
 * Program Name : master_tfl_driver.sas
 * Purpose      : Audited, idempotent master TFL batch runner for clinical
 *                study reports (Tables 3-36 & ICH E3 Section 14).
 * Location     : tfl_macros/master_tfl_driver.sas
 *******************************************************************************/

options validvarname=upcase nodate nonumber mprint mautosource;

/* 1. Mount SASAUTOS macro libraries using filerefs (compatible with %AddSASAuto) */
filename mac_tfl  "/home/antigravity/jimruning/stats/tfl_macros";
filename mac_swen "/home/antigravity/jimruning/sasmacros";
filename mac_util "/home/antigravity/jimruning/sas-macros";
options sasautos=(mac_tfl mac_swen mac_util sasautos);

/* 2. Configure ADaM input library and output paths */
libname adam "/path/to/adam" access=readonly;
libname out  "/path/to/output_datasets";
%let rtf_dir = /path/to/rtf_outputs;

/*=============================================================================*
 * 3. Batch Execution of Clinical Trial Report Tables (Tables 3 to 36)
 *=============================================================================*/

/* --- 表3：脱落剔除及各中心人群分布比较 (ADSL) --- */
%m_tbl_disp(
    dsin=adam.adsl, site_var=site, trtvar=arm,
    ctl_val='对照组', trt_val='试验组', subjid=subjid,
    fas_var=fas, pps_var=pps, ss_var=ss, drop_var=dcsreas,
    outds=out.t03_disp
);

/* --- 表4：两组人口和基线计数资料情况及比较（FAS） (ADSL) --- */
%m_tbl_stack(
    dsin=adam.adsl, ds_sl=adam.adsl, pop_where=%str(fas=1),
    trtvar=arm, ctl_val='对照组', trt_val='试验组', subjid=subjid,
    varlist=age height weight sex ethnic allergy opsurf mhyn,
    typelist=C C C Q Q Q Q Q,
    testlist=WILCOXON TTEST TTEST CHISQ FISHER CHISQ CHISQ CHISQ,
    dec=2, tbl_id=T04,
    title1=%str(表 4 两组人口和基线计数资料情况及比较 (FAS)),
    outds=out.t04_demog,
    rtf_file=&rtf_dir/T04_Demographics.rtf
);

/* --- 表5：基线生命体征情况 (ADVS) --- */
%m_tbl_stack(
    dsin=adam.advs, ds_sl=adam.adsl, pop_where=%str(fas=1 and visitnum=1),
    trtvar=arm, ctl_val='对照组', trt_val='试验组', subjid=subjid,
    varlist=hr resp temp sbp dbp,
    typelist=C C C C C,
    testlist=WILCOXON WILCOXON WILCOXON WILCOXON WILCOXON,
    dec=2, tbl_id=T05,
    title1=%str(表 5 访视1生命体征【筛选期】),
    outds=out.t05_vitals_bl,
    rtf_file=&rtf_dir/T05_Vitals_Baseline.rtf
);

/* --- 表11：主要指标盲态评价研究者GAIS有效率组间比较 (FAS / PPS) (ADGS) --- */
%m_eff_rate_cmh(
    dsin=adam.adgs, pop_where=%str(fas=1), visit_where=%str(visitnum=4),
    resp_var=b_gais_ef, resp_pos=1, site_var=site,
    trtvar=arm, ctl_val='对照组', trt_val='试验组',
    ni_margin=-0.10, outds=out.t11_primary_fas
);

%m_eff_rate_cmh(
    dsin=adam.adgs, pop_where=%str(pps=1), visit_where=%str(visitnum=4),
    resp_var=b_gais_ef, resp_pos=1, site_var=site,
    trtvar=arm, ctl_val='对照组', trt_val='试验组',
    ni_margin=-0.10, outds=out.t11_primary_pps
);

/* --- 表22～表30：不良事件发生率与例次分层汇总 (ADAE) --- */
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AEOPREL, outds=out.t22_ae_oprel);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), filter_where=%str(AEOPREL in ('肯定有关','可能有关','很可能有关')), by_var=AETERM, outds=out.t23_ae_op);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AEREL,   outds=out.t24_ae_dev);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), filter_where=%str(AEOPREL='无关'), by_var=AETERM, outds=out.t25_ae_nonop);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AESER,   outds=out.t26_ae_ser);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AESAE,   outds=out.t27_ae_sae);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AEACT,   outds=out.t28_ae_act);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AEOUT,   outds=out.t29_ae_out);
%m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=%str(ss=1), by_var=AEDRP,   outds=out.t30_ae_drp);

/* --- 表31～表36：临床实验室检查前后交叉移位表 (ADBLD / ADCHM / ADURI) --- */
%m_lab_shift(dsin=adam.adbld, pop_where=%str(ss=1), trt_val='试验组', param_var=param, base_ind=b_ind, post_ind=v_ind, outds=out.t31_shift_bld_trt);
%m_lab_shift(dsin=adam.adbld, pop_where=%str(ss=1), trt_val='对照组', param_var=param, base_ind=b_ind, post_ind=v_ind, outds=out.t32_shift_bld_ctl);
%m_lab_shift(dsin=adam.adchm, pop_where=%str(ss=1), trt_val='试验组', param_var=param, base_ind=b_ind, post_ind=v_ind, outds=out.t33_shift_chm_trt);
%m_lab_shift(dsin=adam.adchm, pop_where=%str(ss=1), trt_val='对照组', param_var=param, base_ind=b_ind, post_ind=v_ind, outds=out.t34_shift_chm_ctl);
%m_lab_shift(dsin=adam.aduri, pop_where=%str(ss=1), trt_val='试验组', param_var=param, base_ind=b_ind, post_ind=v_ind, outds=out.t35_shift_uri_trt);
%m_lab_shift(dsin=adam.aduri, pop_where=%str(ss=1), trt_val='对照组', param_var=param, base_ind=b_ind, post_ind=v_ind, outds=out.t36_shift_uri_ctl);

/*=============================================================================*
 * 4. Automated Log Audit via sasmacros/%CheckLog (Headless-safe: pm=N, sound=N)
 *=============================================================================*/
%CheckLog(, ext=LOG, pm=N, sound=N, print=Y, out=out.log_audit_summary);
