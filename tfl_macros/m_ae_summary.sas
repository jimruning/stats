/*******************************************************************************
 * Macro Name : m_ae_summary.sas
 * Purpose    : Idempotent Adverse Event summary macro producing subject counts,
 *              percentages, event counts "n (xx.x) 例次", and row-wise 2x2
 *              Fisher's Exact p-values (Tables 22-30 & ICH E3 Table 14-5.01).
 *******************************************************************************/
%macro m_ae_summary(dsin=adam.adae, ds_sl=adam.adsl, pop_where=ss=1,
                    filter_where=1=1, by_var=AEOPREL, trtvar=arm,
                    ctl_val='对照组', trt_val='试验组', subjid=subjid,
                    outds=work._ae_out);
    %local n_fish;

    proc datasets lib=work nolist;
        delete _ae_in _ae_in_tot _ae_raw _ae_lvls _ae_grid _ae_full
               _ae_2x2 _ae_fish _ae_fish_p _ae_wide;
    quit;

    %if %sysfunc(exist(&dsin)) = 0 or %sysfunc(exist(&ds_sl)) = 0 %then %do;
        %put ERROR: [m_ae_summary] Input dataset &dsin or &ds_sl does not exist.;
        %return;
    %end;

    %m_get_bign(dsin=&ds_sl, pop_where=&pop_where, trtvar=&trtvar,
                ctl_val=&ctl_val, trt_val=&trt_val, subjid=&subjid);

    /* Inner join with ADSL safety population to guarantee valid treatment assignment */
    proc sql;
        create table _ae_in as
        select a.*,
               case when s.&trtvar = &ctl_val then 1
                    when s.&trtvar = &trt_val then 2
                    else . end as _grp_cd
        from &dsin a
        inner join &ds_sl(where=((&pop_where) and &trtvar in (&ctl_val, &trt_val))) s
        on a.&subjid = s.&subjid
        where (&filter_where) and not missing(a.aeterm);
    quit;

    data _ae_in_tot;
        set _ae_in;
        output;
        _grp_cd = 99;
        output;
    run;

    proc sql;
        create table _ae_raw as
        select 1 as ord_sec, '所有事件' as grp_lvl length=100, _grp_cd,
               count(distinct &subjid) as n_subj, count(*) as n_evt
        from _ae_in_tot
        group by _grp_cd
        union all
        select 2 as ord_sec, strip(vvalue(&by_var)) as grp_lvl length=100, _grp_cd,
               count(distinct &subjid) as n_subj, count(*) as n_evt
        from _ae_in_tot
        where not missing(&by_var)
        group by calculated grp_lvl, _grp_cd;

        create table _ae_lvls as
        select distinct ord_sec, grp_lvl from _ae_raw
        union
        select 1 as ord_sec, '所有事件' as grp_lvl length=100 from sashelp.class(obs=1);

        create table _ae_grid as
        select l.ord_sec, l.grp_lvl, g._grp_cd
        from _ae_lvls l
        cross join (select 1 as _grp_cd from sashelp.class(obs=1)
                    union select 2 as _grp_cd from sashelp.class(obs=1)
                    union select 99 as _grp_cd from sashelp.class(obs=1)) g;

        create table _ae_full as
        select g.ord_sec, g.grp_lvl, g._grp_cd,
               coalesce(r.n_subj, 0) as n_subj,
               coalesce(r.n_evt, 0)  as n_evt
        from _ae_grid g
        left join _ae_raw r
        on g.ord_sec = r.ord_sec and g.grp_lvl = r.grp_lvl and g._grp_cd = r._grp_cd
        order by g.ord_sec, g.grp_lvl, g._grp_cd;
    quit;

    /* Construct 2x2 contingency table per row for Fisher's Exact test */
    data _ae_2x2;
        set _ae_full(where=(_grp_cd in (1, 2)));
        length denom 8 has_ae 8 wt 8;
        denom = ifn(_grp_cd=1, input(symget('N_CTL'),8.), input(symget('N_TRT'),8.));
        has_ae = 1; wt = n_subj; output;
        has_ae = 0; wt = max(0, denom - n_subj); output;
    run;

    proc sort data=_ae_2x2; by ord_sec grp_lvl _grp_cd descending has_ae; run;

    ods output FishersExact=_ae_fish;
    proc freq data=_ae_2x2 order=data;
        by ord_sec grp_lvl;
        tables _grp_cd * has_ae / fisher;
        weight wt / zeros;
    run;
    ods output close;

    data _ae_full;
        set _ae_full;
        length denom 8 val_str $50;
        if _grp_cd = 1 then denom = input(symget('N_CTL'), 8.);
        else if _grp_cd = 2 then denom = input(symget('N_TRT'), 8.);
        else denom = input(symget('N_TOT'), 8.);
        if denom > 0 then val_str = catx(' ', put(n_subj, 8.), cats('(', strip(put(n_subj/denom*100, 8.1)), ')'), put(n_evt, 8.));
        else val_str = '0 (0.0) 0';
    run;

    proc transpose data=_ae_full out=_ae_wide(drop=_name_) prefix=COL_;
        by ord_sec grp_lvl;
        id _grp_cd;
        var val_str;
    run;

    %if %sysfunc(exist(work._ae_fish)) %then %do;
        data _ae_fish_p;
            set _ae_fish(where=(Name1='XP2_FISH'));
            length p_str $15;
            if missing(nValue1) then p_str = '>0.999^';
            else if nValue1 < 0.001 then p_str = '<0.001^';
            else if nValue1 > 0.999 then p_str = '>0.999^';
            else p_str = cats(put(nValue1, 8.3), '^');
            keep ord_sec grp_lvl p_str;
        run;
        proc sort data=_ae_wide;   by ord_sec grp_lvl; run;
        proc sort data=_ae_fish_p; by ord_sec grp_lvl; run;
        data &outds;
            merge _ae_wide(in=a) _ae_fish_p;
            by ord_sec grp_lvl;
            if a;
            if missing(p_str) then p_str = '>0.999^';
            label grp_lvl = "分类/不良事件名称"
                  COL_1   = "对照组(N=&N_CTL)"
                  COL_2   = "试验组(N=&N_TRT)"
                  COL_99  = "Total(N=&N_TOT)"
                  p_str   = "p-value";
        run;
    %end;
    %else %do;
        data &outds;
            set _ae_wide;
            length p_str $15;
            p_str = '>0.999^';
        run;
    %end;

    proc datasets lib=work nolist;
        delete _ae_in _ae_in_tot _ae_raw _ae_lvls _ae_grid _ae_full
               _ae_2x2 _ae_fish _ae_fish_p _ae_wide;
    quit;
%mend m_ae_summary;
