/*******************************************************************************
 * Macro Name : m_tbl_stack.sas
 * Purpose    : Loop over a list of continuous (C) and categorical (Q) variables,
 *              invoke %m_cont_stat or %m_cat_stat for each, stack into a single
 *              table dataset, and optionally render RTF via %m_rtf_out.
 *******************************************************************************/
%macro m_tbl_stack(dsin=, ds_sl=adam.adsl, pop_where=1=1,
                   trtvar=arm, ctl_val='对照组', trt_val='试验组', subjid=subjid,
                   varlist=, typelist=, testlist=, dec=2,
                   tbl_id=, title1=, outds=work._stack_out, rtf_file=);
    %local i n_vars cur_var cur_type cur_test;

    proc datasets lib=work nolist;
        delete _stack_accum _stack_item;
    quit;

    %m_get_bign(dsin=&ds_sl, pop_where=&pop_where, trtvar=&trtvar,
                ctl_val=&ctl_val, trt_val=&trt_val, subjid=&subjid);

    %let n_vars = %sysfunc(countw(&varlist, %str( )));

    %do i = 1 %to &n_vars;
        %let cur_var  = %scan(&varlist,  &i, %str( ));
        %let cur_type = %upcase(%scan(&typelist, &i, %str( )));
        %let cur_test = %upcase(%scan(&testlist, &i, %str( )));

        %if &cur_type = C %then %do;
            %if %sysevalf(%superq(cur_test)=, boolean) %then %let cur_test = TTEST;
            %m_cont_stat(dsin=&dsin, pop_where=&pop_where, var=&cur_var,
                         trtvar=&trtvar, ctl_val=&ctl_val, trt_val=&trt_val,
                         test=&cur_test, dec=&dec, outds=work._stack_item);
        %end;
        %else %do;
            %if %sysevalf(%superq(cur_test)=, boolean) %then %let cur_test = CHISQ;
            %m_cat_stat(dsin=&dsin, pop_where=&pop_where, var=&cur_var,
                        trtvar=&trtvar, ctl_val=&ctl_val, trt_val=&trt_val,
                        test=&cur_test, outds=work._stack_item);
        %end;

        data _stack_item;
            set _stack_item;
            var_seq = &i;
        run;

        %if &i = 1 %then %do;
            data _stack_accum; set _stack_item; run;
        %end;
        %else %do;
            proc append base=_stack_accum data=_stack_item force; run;
        %end;
        proc datasets lib=work nolist; delete _stack_item; quit;
    %end;

    data &outds;
        retain var_seq row_ord var_label stat_desc COL_1 COL_2 COL_99 stat_str p_str method_str;
        set _stack_accum;
    run;

    %if %sysevalf(%superq(rtf_file) ne, boolean) %then %do;
        %m_rtf_out(dsin=&outds, tbl_id=&tbl_id, title1=&title1, rtf_file=&rtf_file);
    %end;

    proc datasets lib=work nolist; delete _stack_accum; quit;
%mend m_tbl_stack;
