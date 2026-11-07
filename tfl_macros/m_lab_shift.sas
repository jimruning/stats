/*******************************************************************************
 * Macro Name : m_lab_shift.sas
 * Purpose    : Idempotent Laboratory Shift Table (Baseline vs. Post-baseline
 *              clinical significance cross-tabulation: 正常 / 异常但无临床意义 /
 *              异常且有临床意义 / 未查), completing all 4x4 zero-count cells
 *              (Tables 31-36 & ICH E3 Tables 14-6.04/05).
 *******************************************************************************/
%macro m_lab_shift(dsin=adam.adbld, pop_where=ss=1, trtvar=arm, trt_val='试验组',
                   param_var=param, base_ind=b_ind, post_ind=v_ind,
                   outds=work._shift_out);
    proc datasets lib=work nolist;
        delete _shf_in _shf_params _shf_lvls _shf_grid _shf_cnt _shf_wide;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_lab_shift] Dataset &dsin does not exist.;
        %return;
    %end;

    data _shf_in;
        set &dsin;
        where (&pop_where) and &trtvar = &trt_val and not missing(&param_var);
        length _param $80 _b_cat _p_cat $30 _b_ord _p_ord 8;
        _param = strip(vvalue(&param_var));
        _b_cat = coalescec(strip(vvalue(&base_ind)), '未查');
        _p_cat = coalescec(strip(vvalue(&post_ind)), '未查');

        select (_b_cat);
            when ('正常')             _b_ord = 1;
            when ('异常但无临床意义') _b_ord = 2;
            when ('异常且有临床意义') _b_ord = 3;
            otherwise do; _b_cat = '未查'; _b_ord = 4; end;
        end;

        select (_p_cat);
            when ('正常')             _p_ord = 1;
            when ('异常但无临床意义') _p_ord = 2;
            when ('异常且有临床意义') _p_ord = 3;
            otherwise do; _p_cat = '未查'; _p_ord = 4; end;
        end;
    run;

    data _shf_lvls;
        length ord 8 cat $30;
        ord=1; cat='正常'; output;
        ord=2; cat='异常但无临床意义'; output;
        ord=3; cat='异常且有临床意义'; output;
        ord=4; cat='未查'; output;
    run;

    proc sql;
        create table _shf_params as select distinct _param from _shf_in;

        /* Full 4x4 grid per laboratory parameter */
        create table _shf_grid as
        select p._param, b.ord as _b_ord, b.cat as _b_cat,
               a.ord as _p_ord, a.cat as _p_cat
        from _shf_params p
        cross join _shf_lvls b
        cross join _shf_lvls a;

        create table _shf_cnt as
        select g._param, g._b_ord, g._b_cat, g._p_ord,
               coalesce(c.cnt, 0) as cnt
        from _shf_grid g
        left join (
            select _param, _b_ord, _p_ord, count(*) as cnt
            from _shf_in
            group by _param, _b_ord, _p_ord
        ) c
        on g._param = c._param and g._b_ord = c._b_ord and g._p_ord = c._p_ord
        order by g._param, g._b_ord, g._p_ord;
    quit;

    proc transpose data=_shf_cnt out=_shf_wide(drop=_name_) prefix=POST_;
        by _param _b_ord _b_cat;
        id _p_ord;
        var cnt;
    run;

    data &outds;
        set _shf_wide;
        TOTAL_ROW = sum(of POST_1-POST_4);
        label _param    = "检查项目"
              _b_cat    = "疗前(基线)"
              POST_1    = "疗后：正常"
              POST_2    = "疗后：异常但无临床意义"
              POST_3    = "疗后：异常且有临床意义"
              POST_4    = "疗后：未查"
              TOTAL_ROW = "合计";
    run;

    proc datasets lib=work nolist;
        delete _shf_in _shf_params _shf_lvls _shf_grid _shf_cnt _shf_wide;
    quit;
%mend m_lab_shift;
