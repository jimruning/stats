/*******************************************************************************
 * Macro Name : m_rtf_out.sas
 * Purpose    : Standard three-line table RTF renderer using PROC REPORT.
 *******************************************************************************/
%macro m_rtf_out(dsin=, tbl_id=, title1=, footnote1=, rtf_file=);
    %if %sysfunc(exist(&dsin)) = 0 %then %do;
        %put ERROR: [m_rtf_out] Dataset &dsin does not exist.;
        %return;
    %end;

    ods listing close;
    ods rtf file="&rtf_file" style=journal bodytitle;

    title1 j=c "&title1";
    %if %sysevalf(%superq(footnote1) ne, boolean) %then %do;
        footnote1 j=l "&footnote1";
    %end;

    proc report data=&dsin nowd split='|'
        style(report)=[rules=groups frame=above cellspacing=0 cellpadding=3pt]
        style(header)=[just=c font_weight=bold];
        column var_seq row_ord var_label stat_desc COL_1 COL_2 COL_99 stat_str p_str method_str;
        define var_seq    / order order=internal noprint;
        define row_ord    / order order=internal noprint;
        define var_label  / display "变量" style(column)=[just=l cellwidth=1.4in];
        define stat_desc  / display "说明" style(column)=[just=l cellwidth=1.3in];
        define COL_1      / display "对照组|(N=&N_CTL)" style(column)=[just=c cellwidth=1.2in];
        define COL_2      / display "试验组|(N=&N_TRT)" style(column)=[just=c cellwidth=1.2in];
        define COL_99     / display "合计|(N=&N_TOT)"   style(column)=[just=c cellwidth=1.2in];
        define stat_str   / display "统计量" style(column)=[just=c cellwidth=0.8in];
        define p_str      / display "P值"    style(column)=[just=c cellwidth=0.8in];
        define method_str / display "统计方法" style(column)=[just=c cellwidth=0.9in];
    run;

    title;
    footnote;
    ods rtf close;
    ods listing;
%mend m_rtf_out;
