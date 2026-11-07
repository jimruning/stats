/*******************************************************************************
 * Macro Name : m_eff_ancova_mmrm.sas
 * Purpose    : Continuous efficacy endpoint modeling:
 *              - ANCOVA via PROC GLM (Type III SS, LSMEANS with OM & CL)
 *              - MMRM via PROC MIXED (Kenward-Roger DDFM, Unstructured Cov)
 *******************************************************************************/
%macro m_eff_ancova_mmrm(dsin=, pop_where=1=1, visit_where=1=1,
                         aval_var=chg, base_var=base, site_var=sitegr1,
                         visit_var=avisitn, trtvar=arm, subjid=usubjid,
                         model=ANCOVA, out_lsm=work._eff_lsm, out_diff=work._eff_diff);
    proc datasets lib=work nolist;
        delete _mod_in _lsm_raw _diff_raw;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_eff_ancova_mmrm] Dataset &dsin does not exist.;
        %return;
    %end;

    data _mod_in;
        set &dsin;
        where (&pop_where) and (&visit_where) and not missing(&aval_var);
    run;

    %if %upcase(&model) = ANCOVA %then %do;
        ods output LSMeans=_lsm_raw Diff=_diff_raw LSMeanDiffCL=_diff_cl;
        proc glm data=_mod_in;
            class &trtvar &site_var;
            model &aval_var = &trtvar &site_var &base_var / ss3;
            lsmeans &trtvar / pdiff cl om stderr;
        run;
        quit;
        ods output close;
    %end;
    %else %if %upcase(&model) = MMRM %then %do;
        ods output LSMeans=_lsm_raw Diffs=_diff_raw;
        proc mixed data=_mod_in method=reml;
            class &subjid &trtvar &site_var &visit_var;
            model &aval_var = &trtvar &site_var &visit_var &trtvar*&visit_var
                              &base_var &base_var*&visit_var / ddfm=kr;
            repeated &visit_var / subject=&subjid type=un;
            lsmeans &trtvar * &visit_var / pdiff cl;
        run;
        ods output close;
    %end;

    %if %sysfunc(exist(work._lsm_raw)) %then %do;
        data &out_lsm; set _lsm_raw; run;
    %end;
    %if %sysfunc(exist(work._diff_raw)) %then %do;
        data &out_diff; set _diff_raw; run;
    %end;

    proc datasets lib=work nolist;
        delete _mod_in _lsm_raw _diff_raw _diff_cl;
    quit;
%mend m_eff_ancova_mmrm;
