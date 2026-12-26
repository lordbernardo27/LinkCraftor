"""S05 R1 evidence-integrity correction candidate; never installs code.
Replays exact Windows baseline; records the independent S06 zero-claim blocker.
"""
import base64
import copy
import hashlib
import json
import runpy
import sys
import time
import tracemalloc
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd().resolve()
HOME = Path.home().resolve()
BASE_SCRIPT = "LC_S05_CAPABILITY_BASELINE_QUALIFICATION.py"
BASE_SCRIPT_HASH = "febf00440d44bb0a2aa32de25c1649ece77e079ef28eabda93c918d48d957231"
BASE_ZIP = "S05_CAPABILITY_BASELINE_EVIDENCE_20261224_020709_255446.zip"
BASE_ZIP_HASH = "47866f599e765f9c471b906eae81c1f8f7469b6d2f32419f1a47310ce7192a45"
CANDIDATE_HASH = "749ae4899a88bc49f5e864e5b7375109a3b32c914c21af51897c24dbd6966ca2"
PAYLOAD = (
    'c-rl~?RFbEk~a8%&Y642X74#8PEjhm-mcmnO{?dqWLA~BWyvGSH9e!!@TA0)#WqE%nWSxX*;lqd_LBA%7N42;hyVhaNlA9A&h9&H'
    '5g7;sfIuJ+@x=f4|NOsKi}_798eOfHt3@#yWs{rR`C^&nv)O!^FDLU^`Op9K&;O+UdYzZo)5%5k??u6X6eN~+x0Bf${rT?fZjimq'
    'Z~5PNlYjoFgQFk!_jV6P`-i8)gM<AahlhK^(a*!<ll`N^Y$xkY=WiyL`E)dyEsN=N@}`(w7Nd91d-ChcX<nAufo!vHG#M@y^To!`'
    '`E(`!XMg*j|0!et^?JSId{P$U?EQ5y%P#ZTe8#`kG%}M&b~&Fd7y0F~%<@H%y_?LZ`LY;qF(R`2adDN6-sRKDnEicJKKpjGnoX9B'
    '*LTHiIbYmuEQ)e9U7DR2e_Kr$t>VM&baFXa4tO8sq+GHOGX348C<p8xm($gl%Z~A~n#_vq@5N%Cu@O&hO34DJ$vZ5Wpkz;5Z;Itc'
    'B{R`huvGT?vUyotipfL1&_C<um-7|lD@J`Jn(1#QSJ?(zB-x~#%*tiX<hUVN7-Um6&VDvu@I_H<h>!ZLSteS~mhyA`A8RIi|IJP|'
    'EoPF2_}U?^c{b?t7W&Ux`24>GpL%?`^!8_BGONX~$A_4`W<6JPbGKEEbIhf9b}s*Q#g+z}M7FSuzcE%68|?dvBZDC(D|j^3E-~3p'
    '8G@Q6-D$<Ou?R+b?dUeK#bbV}S4QAlYgHgC!(zo<Ay!}bN>QuD=1i>`i+;bUF!dyAp^EVVOF}J+EjD$<Y`kH~MsqS5_xeWjYTaxV'
    'AC|^PisNca@zwSldm~oLOK;oJd@(K-Jt4q)J+iL^t%QAW0FN^p&kH#RH~I4N+R&bQX;+fqOJ9HOb?>iw(X{oN_qVOR?3ek1DO@IG'
    'wr)j_QjYAelgla7-~9K{<#o<PIDi_kFV)XA(IuNUn;id(yXxg~=Jd^FTrG4)*!{a`oc$qt2Cj8JhCl46M!rhqEDYGMi@s{SDO;*d'
    '!GG>|C*-WW%^d}EIcH~_C6(gcWGv2Zex~{oa@7JS(0Dz(oRlR$I005Q8y36oxS7Cp8Sm9$mkF_$y;)w5#E%ZwV)De-eKmL42AjVD'
    '+kNxAK8l|4xssi*|M9#-!3%~pQ;UMxYHGJ(_Q{(C(~jJ#5a+2{<$S5I1~&y~U5TFQk2i+hvNxYyO%^xV>Xr*6zo`V7<!=^+`1IeE'
    '2*w3he%zk9Vy4rIar~}WOs*L3@*vWd3zMJJ5Wm@}`%h3(QV!$E)m5=5Ghu8R3P}_6XS{PY5LN-5ZvXDLK6Ulw7v+4qS{7=~tS!%m'
    'n9uGu>h1Hk&-<$d!v4(<gtu&T)_6dn4>DiU>~9y-`Q=-Fdb0n0n=jb1%WtpcX_~xfIQQ;hCb%E_%SH4nEWHachzot9o%NWMS8RnZ'
    '*a@sZ>z$uTPRri8tGSt&F68>C#?sGrtc6qma9*z-K5vqy5bN`5-N-+lJv&zxhOuyib~W^Iy{Lnq^1oMKo|#>q*Q@dmdXX9}EBfaR'
    'r)$b?McI6{ESaE<jV`*VCM#W&kJ)X?{($|ZU{^9`PKiHO)-PA4VlQmGvxXqGt~?6*-Vu;9Nl5)KbiaK?Qsm?T;_qe7TYU(6b5SyG'
    'c@wcJel=HPrRDi%VM=hayyNHYWpTSSfAdWX>%ZRZ^&&5e(X5!fxxSb$uIKZyO?o-Mom`5m`OGBz30yY$bh@GCCw9_1E-XHPEg^w&'
    'qwkNAsU0bw&2n|KVK@Hzcm3>-*|V)@&z^nz-20LrV38HT<tBySKq0a&*cH9LyjKUJ?xofsxj1TiC#T0phd=iC?8|lf#~sG~@3Ugc'
    'I_$kXdNDlSJsrBgf2V#w*nhcyI($(dp20QF`;-F|y+`C>w@who&>ghw?q*U7r7A?A4Ux(Y0bM%mANgDE+1aoh6_sKg$(zr%-VSH1'
    '#{u^zowH@!&o=+aR?_9N{%dWz$p7)P>OH$G*x_<DVXFSsHCx@;@3y|%`ZhaJH@s><=3vz{7FXP=1sz2f#T&M3xA;(b)6;9FLfIyM'
    'Q)IWrf_=txj2b@gWImhTRc-f|@+3MuI#oPxvW3NLn(DT>D5lcmc0IW*2fB@LeNC?JvfD+$<js{M_n2_6Q7POZx}oBL>C9CrsO2To'
    'owGMy18uG`J;El^G}@}BWie%f%A{gox{0ZKwxrnqczt}p{$IwybTWG@lwr-l`^ALG{iL|bnI^i-UKTg(E@}48w@_xThAm_As`c(D'
    'N8cskEEPk&sWqeilCaxtt<pn!%5GL{02j;_X10XrX{%R%**C@z=UN@*m)A^Oqjy|3^O<?;V0+YO!`exbj`WeX8!oui7t(`SX1$nj'
    'V6Iw=hFSKj(iO?caPM^g=x{XrdH;oQAs-J<ULTx}_Kse@Iv6so+Ex}p1)(jb%lXaiv{)8x$9T&%lRHGAsMb8Erb?X5Zdc3JBaypX'
    '{QY)5om}3z!`eMQ-QPPHjt-9aGr;Nb?%~P)@bJ`n5Lol5my4Vo<NOeJ*R;BbY%(L0eeJFRP&kfL6%<STnZIkK$5jm&SAVX<l>eOQ'
    '=8LUx;bOR)Pp8_2UGjrncvkq;^5%AV2TGv!OA3D^lLhCJxMCcpFdwJYtzq?P*Sjk@ho{Cu+H+l=nH*y+8*IlIZy4$>?(o!JH?8D^'
    'arZassTEy;Jj&C*nzOUI38(8ju?-(K6Z}d(l4$Rfap!dwt$U$4H)Le7z&!{Z%^JA0<)fZ*+ff9h^u>6@iHJKDGb5+s70BGt@8^rR'
    '?8eFuz_EG9>W$}@EAEnV|6a~l3)Y$&P0-(+*1~_vi10U8>xYZ^_>S$QE9;NilTs6@hQnt~41kXx8{0PEB@OIe@ln--npOEBzZl!o'
    'ayXwA&K<O8GN0)7^>4FRl_$8KUOhfJ^zH0d@qa%#ir=5}X@1AujP_JR4j@zd&ea=i16{JghSp^pY$2cBU{2gSpR=ZzrO9q9-a=dC'
    '{8q(hJD=s#J9d<N%V;@Y>K8vQo@eG?D=)12MPKcT*{Iee@~~WP^sQfK(q^!JuGg)lZGtaLw#sR{qN>|Js8P1CRb(D|6YdLOv*1vN'
    'bu2&9dZsSgVqZ>fH{2~|Jb1J3T8|Po1(?QR9U1)u$ICqw^^nE$w>|CcclV1G52E0gdSmR_uk}AZg(t-3XDc6%oo?!1f#blpgzb4W'
    'RIlUL`b}7gB4749o7S4XYbW%8ua?(EcFT@RW>u&U!|R;yd0S7~a;b)#FPHh{wKx&QM?K&D_v<G_@LUN9m24eeQb{{<;tP?J7rl!X'
    'eR=UXJ>A{=Y51bI?GHLxwsJwL=$`r&LGvhOEC*b$HQK`{{3<^91pICdKjsqgq%Ow|czkWw2)5QbmC0>>H=XBWE|rN?r|kuDHDTw|'
    '<nPkIhA%!~d3!t2B;_x3>H_sOgGm=-CZA46)oOM&N-+*|qZZleVpXg|X;f!{C2BE;klUk)Kq|#2uG=H-ChgtNAd@^@iJk#Z61JHZ'
    'Qk9NDm$3XS%gZKHyU}C=lWb+iL7%9ou6#BYp7gQ@Ss`W+N7aS$Q*^c#>(_nTJ)zV|Y#l<uN1gL1-^m;C=a3a~Y?Um1TLPFXNY7~s'
    'DlQMzCF_|c?v$vXg_6fF=cwt}ot1lk5>Sgkcbp;z?*{di^cp!9YV|v!2(0TFNJ9P=(<7scJ9%~a^_`<Y42M6nSGTiw_2VwY9q^y+'
    'Bzjk0*9`4ePoAaP&eD4ecPSq1-+>CRCn6*G(R1#Ex^YfqNQi&WJ~wIE5d|v#^G*FZa_6>ah%ej#LrX`<xvKn(sP52V){toR-YUUQ'
    'pm06c8*Th9SXMuS^aPuNNbMb!J6``PNVq?y1_tgaoqThf&ty=xj%>AFtTj0%MjgqRwCd%OpsZ@v10Pso2Xf6&=qtao9tb8}#fJNH'
    'qIB!)xQLCAj*?4T<d%GI7i^64RXKVyonMH6fN}AG$$~ou-OFATOe}fZj@^aA5yg$~GnE6#)$EIc3D`T?v5T7#@&zgxZR2*vHWTTl'
    'WLYxGWV)Jhw~Pp<LT+E4#YY_;zy%OT={rUU&Jl!DgC@x0S}wOrpBU~G>|`gb1Iz7a2*GpbwPn}v$|bRD_+&v3rZdY%bKj4N`Z6tl'
    'W<{W53Dmo`a%omwQD@GSM(y0Jz1H11P-?ZRLT?SZ1pFpOvrn|?bw&XAL!D(1uwHH3apHtpBZnO9x6>5VOPy<x%3x`)S#@^fzw;w6'
    'eVXbwB{3V-H6A|V_<v~;_;OfhCeP=CxIt^$E6&GytoEP1>2eO?db&WTnOX$qN4>~;pg1f|dcdf8WbJyDIXE)(fUE+)W+Hy=js0?*'
    'ctpbHkg^7(P2_&UFDqtizr`PRV7lv-Vigo2o)+fp|K-oGs2G(Q!e1J^oHCL?F-tPC!jJ`9u5NB}b}87&ngy*?=?m3mP!dF=R<s)r'
    'iLi2A0agH&qU|bHEBUf{XvwY|is#A+zZ>~ZW6fneoXm7s-~)v{I-Lzy-&(pJ>IK*RIZyCzytr-`^UFe<K%<%(ePyw`)Wu}XIvHuN'
    '{dmM9R-DKN5d%ER%aU~^){_bnF6>|wp0m1`vH8kb^Z7yqJ6so+Z;|FY^1F&bM%u~Q6&h90%*TISja4i%@`(zgkO9hUOsvU>$09q4'
    '4m}yMT(z@)TP>#W51f#Q&w+owp1iqctLmEXx+&`yY*ecF=h2Obe;$dbXlyWM)TG-24&cG&)eerRSBw#^qxJL;`LrzBzskR!6(4TJ'
    '_^WKeugCNEGnF_f7F!ScaLkzIpAmv`M9R&trgZIqX=fC@aLNIfEU-##$O)Ko2)@FmDr0(G#(1dhcTWGeT+hHQzjvCdU}(23$QAp?'
    '?w^OF-MzixE1pPVQ?jDgw&5@c+I`$6<xHX7sTmR1u1}LvuuC)8u3eWVB}$jA$5_(|c4q|$w(HR%73{PMK5W-vMJCvp;p}PG9qKi5'
    'I$Tbc)3(b+(g-gU6T!mmu8tq}Re)*oIiI<<qq9~(GYTZ3UP<lGk?3rPfD^`R)2Q>JdfTQ-uYZIBbhvYL;NAiZettLlZuIR)o(fIA'
    'x5hJK*Nd`Pyekq|i9~YH=~PQp1(T+VM4D2qzLr8r{1k}gAb%UO69FQ^a53zsPtJJ?TFl5|lQw1=yLzZfd)?-XGR!D4Tmy1vbg`OD'
    'mknr?lQ%PEyDZqUUAi`NIz^p+IFj~RQ*tu>Fm*~DB7tiOoe1I5LMIlwcO;C<xs}krwC*hQ&tkWc1Ob3|l?J=i&lGdbT2iW*O_kk6'
    'M0Dw!0=*MhIA${$($7yL#p<UzgPHHi@d(<jYfD@Ho_A?D#q6*%9}-3ap{P78Ql>MMv^-;z$V2mrQb&YwN8|Fkm@Km51Dhr8|JFm)'
    'NO1zzM+N4x4F)Gl*Sa{80Ik#)6Hm#E5~ffysoCnZVoH*<JomatlIF^9al>KwtTbsiGn#Mxau7<87A}I0lcU8&Hrq)|u@9`*pgU61'
    '31#Dw?w@Uab$em#MkN&2UH3j$vDlY9C8rp}sc`j+uKUv2zzuBOE^PN)&rS41p!wQmk?O=q`A-+?(Eu#uMk}D+R0|_Nr&?cd_Kxw+'
    'l$zZ`i3x#m6-RC|P$c69Md$OPY<oQ<IxZH;Yjx2)n74|`b@FI^7Kj0mWi+n+>>LdUR6rl$!TND<spB10k#)eRD~y$3Y+Y<DR<vDs'
    'K!|e$h}CPHF<?aZAyaL37@lbvBiMM7bv|HhMeDS|R(TPcN^B!qF)?ci*43k~azsgix?<h&SNr;nY{wcupA6`CJHSmwE9d|>wVJns'
    '5fyL@PK^tMytcy87tydOKpBRf`AuFsdtKH>>t>~fR5+Uo<msghnH=h4N?pfyS`*sY`07}n!W*fAmcc`Q_$vC<WcCv+uFD(F8L+4f'
    'vi7g%8a>Tj&?2z4TF*iwHCfITZq=8!n&q`k$ms!=v8R^Su!_apZ;BDFYx#P^NM601f^$Sw@#q%icJa}`$s-oP=5p?Da`hz3j9&gT'
    '`#-Uq866{kPYhdAn#Qa?#I1{leaEnZzEv<-9RXg<RyXXRUKX)LmL}>Z6!vx>`ld~k?PJw&I?A@wL)g1$t|Q_WWH}ghYwE8@97<f5'
    '2Ut%qu}Yiqbttm6a19MAe5JKJrmR6VxkBUqhR(Ku4jC>m^R??kk&Q%}UuznObrt=3GAmbCSCh*L`~D6eOO<)j?3@?AQx#)9n&mge'
    'z{=!;Vm)g=#Ac0qBj*^xLQtLrak%vq1Uezy7>?$ZS6dwuPEpp?B^L>>$NFzPooaL2QvGD<qaOZc&&3!MrxNmkH=T)s!<+&U=fM4n'
    't#UU$3aJHnpxQ8q9is(~YSw!bdF4^5TsDtm!MYVL9LWW$h1{q3#DiUmz^WIQG|{a+vqZnN+|J91^5q6Qaod0HnJY%l#QkKiM5W<M'
    '_`xLNEscju<pD(SdFA$4WuXxG%w9M_w_2e-&L)1DSmqaO25)#&!Gv`IruEd1t^RLcWxbC*=+EI34F8Or0tv*Jh<iPxl<c-($Ewca'
    'R(YL&^X+%YG&$nhVw}#$MaUdjEw46zPe1<qTi3;hF<UR?a-)B?{rtQ0xcUUT2W11P3Gc~yUF*BP9s{+O_Fs?|t7cOmRPMMjhFIVc'
    '99W4;X#g1~h*h_Zu99l$Bjk+R3Pz-E0@J`Fwf%jIaZ#E6C=<Fxn1U4>5vLcmp)s<^K8g%am^s~W1er`kHo!plhHO9q?-4exi=1ah'
    'kEX@DV%m}on^qDVRTU<LgP4!lCX&>(RoSXd_ZFcBqlXe?8jK&vj-d%Zv>#IB-()XnrPi7Uhg35*tcwuBjdS^+TzMk;*f87!)QtLH'
    '+fpQF&~FfcfnVg!qfpljgSjxChuHtC1KNT!77~%Tinp0=K_F?8-!m&1PP$3z*dUYCJr{0%$?U`qcyMW@E%wS9;ZeBl_MA;BO&(SL'
    'kBiELa0KRq2vT0X({0EWw3}A-xNzN13GfLM#=n7uf>4qr)YikLq}>stqPE$3_!OkOljm(W@|16Gl3pX`yaI>;uJ{vBgdr;9aNpr?'
    '`r)6QK*R(YEb{lGa&>z<U#PswdzAvv`vb|LPDz!qk@0<Rg>y!hszbFS4#AxG_AE-Wjd(O3NR7+6cxDW+8Hs$OQ16ginGzF}D-g5X'
    'a7+X~+HQ!m^G3p%6>n5ZCC>@QZKjk7^k_EX%#KHonl32}Vx&9Z^ERI>xKHmM*A>FRx)+rDw@<L)s2zSfp+MEfz|F@hLk`aU4GFgQ'
    'YIyi!|M15iK3n<tulXh4fPNZqOUg5zHL*78D&cQbC;N?5xMEAfe_Q3#sxa!P_`uW1x}(n69gBN6o5yY_R(8ZRuM4`4<Q^!O9d%N9'
    'sju_N%ub{2hVW8Zg~`i<xa)`*0iN?BjBXIUCR$@8rpD|4;CyW3E}N2XPb8X_e@`UZEFYgpJTX6?Du;N!K9N!^f1gMOKqzZY48=2R'
    'PO<^s0Cj??_yaCINHbXf1`%?NXGjDfm+-EMfbW{o%ozGEJ({(9K;LdrHr@9-J0D<+olC_mBwsGsSX>aC&)k}}n?kJ#{)&{uhW&Yg'
    'hs&f#%lLy>%4208X9j(ONZ<f_2?=zIK1wEZi#<jH-9{fF3EjpXANw&7Ak-i4*KY~$qXvCT?0~?6wR<ojU8-H8At24+bdRU&XzX82'
    '72XHSNk<9+^@G3{T=s}cu>mlk(RWqC+z3e_;nUVAFb1eC0f(0l*41<NC@mZi3%ah~)nLmiHJdO}4e6m7gKIc9g$}jhem)<_(7iOs'
    '(7l7*{g<QHhx?}|qwinuADlkngg)VfesMUVNYvSV0eup2GZDXMgYr07ht#xH*SDDpT#8%T`e+H#2cg=?T_Hy{sYlJ8*OT*mj9-rc'
    '!j!i~D@R&o^!UJ)YQsk?N609ln1W4gQIg0JV{|@a%5py9|3`ira8V-N(+oB9znzfL7Gc<dw{3zJ>&FA6BgIxPmFb^a37itDqY(q('
    'D^X*54}$`GuVAj>fj?R-SNw6M6?gvYK`V0Jo52%qZDYUqW5KPZ`MHsgQ~cUbxVac^t_o-z<?r)FF^auD`zX3q1Mgb{M;FqfEunPx'
    'D@<8-(la?tmJXV(2Q{n8V=91K4{p>z-GxAO74|Hz^-~ud)VLdUUyJ#a!_v;CcR@s4CiNKym{qxVOo($I`?kW3Wv$pzSL5D(U2E!$'
    '2RtMI-&VDE3LEvIBtzrsF0}s2D*crS{Z&2=5ZyplE4~_yeW{k^psnu<?<}iwR5kPx#gB)QQ=U89{pBF}BHpjIV|-C9e_LH-s$@dx'
    'Irm^jx)^^D!Ps|)t;LU9TRc1`crw#9oH`hvbRs&#lRm`t&teTc{vB&`yMi6h8f4h<cSJ@;c*DS8m$f^?<G?P}DIdvnjqnYepBlbd'
    'o`JXQvcpuJQ{>G9us%9`v46UMbm+cgEQ&3@047r?Yj@Gx_>W0{<3IlJn_u4dd*JVrtB<Q0J5|b$?9#(;mK?i1Uw+I>CezuQEH9A{'
    '{{x_DhOU|a8yF3<EKW|l9?ZpR`SE)GzF-RKV?JdE$Lh`XNA-W+Ul;tq`gm6?KaPv?mYo7?7}@YI9I<>2^CW}EKIZI>xfHnlALmOp'
    'B0gEOHH>5T;B<I=xO=+)^RV+3#}rtRk3TMQJ^(q4_e_<1EGFU)Gx>klF*ygj-ya?Cu48&Q;#Bb==bHHAl_+U14TF#6>hhXxqL1Kb'
    'lUXKbktb!9AIsa~QiR=2r*~@@{(rvSJ=p(&9aZZPz^Ytvwm;6V*!ALLIln2ElbfRa$WDY}A%0;uF*!6?7B~6b#~Xg(;)>`ZzhLdA'
    'lea}{NmTmQa6l-X%Tz8nY;3sf?|iljHo*l`E35M3H9zk@@-vy8Vodeh+&Wy=oJ^Sk&5n&ZjS+|9_Wyo7+xqwI|JXeLrTpsSfc-yC'
    'i*j!N;g<`Sfs5i&aL`;1iUMV{)p=ixtr7wJH&t;=o`m}0|Cw>lj^0mr!jrmViQlZ#Q(W(5+KYvh&G(>yRbX4p#rpTHcUfIq8RhMf'
    'PxoiSGypDtL9kPCQ)XYT3J}ecGl}Csg-Q?9;<I5>`3*ZCkCk{`^!8f7+ngImUx;V*ZGL$k_{j5&zZLg`vFj@IEo*Wmec0RC)pVYl'
    'HzRR52XF}4g<9Uc{UzhNO9X3du?fhk9r@2KUP}FT<GCMECI}(u8-@%}gn_yV94%~egAp;?ph>S)@^pa4mT1R@i6oj<>C+(^JUR`d'
    ';LI+XeQP&EX{lupAfs9!spTq)BR%ETb8?FcK?|G|6bbqXUQB_QLD?V@i3ljguXeKMaA&3lJi|H^jeIccjbM94H1JexuYIV+vjOSV'
    '_$xj-R3@V0fzef_k1Y=OV_%}SeH>63|1+8CuePoxJZ++YG<U6m<FG-_5{EU2b9W2nA+Td|F(0oki*htyjBfJ9+j3N8cm%Q@s=HK('
    'ctuVoa?BUvIfg%R1!>o}nK<z(yCp!+yj8?0vKt)t0WK%+iV%;6QBUDg*yvmWZ0BFh7kPwb+h`7UFdqvKu6Vjx$Y*%{LdzczM3OZW'
    'OMVvJU4Daeh~ZjY(pF>kZ0p~?9Yohvu$i$$g6*uSXDxq^Q#2<uNYj}cPW9PZ1&kU?bd4y~(SUktMh`_mx!Q`eQh)yS2h)U*7IZaW'
    'P!fFY>>a#50j`-L5mZ}LzPOk##%%vc?-@joEs@_3BIidf2KVmOMhe2(s!U96djY8sR}-H5P?J1^r1D{deu&n+Z)VTG8PG6c#RrZV'
    'ur-~(XJhy6Vjko{V7fLKfevpbvq02MO}Rga+oRk__$F>npaZ(%2AqN_dRHLUj~MjUl<Dos?M7eDXvwdj8z>U!<uy4nPA-J4g(lAi'
    '79@UM<O@Q%2n=-99`SYqbr#vkF@2`Z4!Pw-euLV^+5(Z=8>7wi`R|i-oa5J6pMpCc?w%wnH^aWGG@N`v<-)kgc|AB-xqTZ_Zu-hm'
    '&KItk{<gT=ndUba<2++RxY>qQJpbXW7lGfBjVy#MgpP4vJ|CbZ<*Wg$ZuuL^Sc6~!@F;eIl~ZAmzcs^O8FaDmTO@zJaaleeyi^cG'
    '1I#1w5J5ip)11y-?y|z&3n#Kc$ynDyRb7Uw_V6#9(;{K8{A$WH&&yW_!_#38TPtVCn;trsqWBp98<nERF;KVh+_$uQH3t|@Q%^n>'
    '%NU#CUtS&T@9m$CUhJRj9lbt28IDf&e>~hhIOzc~MTS=Z3$s-!p^tqH=WA6Jlifh5+)!9{v>`<2Vm_Y+IIshP;^-4_&|^6fmpG>2'
    'B$}O!V9|I5ScW|{-ZA6~q6aw&tPmc0(JX?nIWK1XATdhJ(P3)(wtY41_~Tu-l;`S)Jz?gi12m~qY*;;6-0Apv)X(qrZVaIQe5)*$'
    '<Kil3RtV}~H*1JE$Jp7ql{W~F4<48BW6AJ)qatzZAciXKAR57d);qSCg8DK9f}O-pF=|8LK0Pa&8J8|V|Dn^TW0Hzf?I?>nnUPMD'
    'sgrx}G^d)}`$MKy)00?an5NXM)kzyVs#iBi-_Mb9T85I0um@YQpq7l_fZ^8DApGU8p8^f~l&(W2OMo=~)1(xJ2)*h->$G{D;8h*b'
    '_1k@wkmBEa(hd+f%LO|{^rZ)2<P1uNi{zuoPq_IkB}<_h%t)yT3iBpRk(88@M3I!2(uiUxH6@8)AUh?AP9Q-gi4Gx0C5c`v-y&^='
    'fGHOUiRMTFo|aVpvCj!L;6)m0fOpLmd>+3#X1Dzp2?zp7%Fd_O6ht7s+b(bf(tB+WCD6FfHfRFrowf%QNbj>Pra*d+2CZP9pv|7%'
    '-P(Z(l35D&`Eb|-_kc;@`88Uh5i~|2@YrxvrhAg%7zEwm21LZt(Phi`dIf3DS4$Gvz_X|~F63ge3GhY|fgfK6ap<=~z0pRr7(^+6'
    'c+X$0igDmR2gIZCr>1hF-{vybjThRzmXsuKZFQp~K@Qk->R%o>ueZWtmRlIVpaD6(^0$#gq84J6*NfQ3jgxv`h>k@DU9os4;>!HA'
    '*zBTMzAuVdHo0L2|0HMD_MQA(GhC<D@`T@Pd0k{>ep47pzuGeeB>LXucS-=fcxXjZcR$E3R?BPx<n-#qSk}j;_gPlSyGmrenlOn?'
    '{$4;?y&{d+Z)u@be_h4%W%4GwT0q|z7}QX^d&n5J^ML*I-zt&+z7v6w<-3L~V5Fx;DZmJ=l>Fboown^rckz`UPY1^NYAu&wUU2xr'
    '+gW1mrh2b;@@rFbgo6WJV}dYgYH2yb_5%TsEgTwS>sL0-MKC`Y;h=A+6=xh>A!N#G%<NDoF_oYIBt+DuI?<U1u|pluz;h%Z6ioP4'
    '5l;U%6fm`r=qsucA3J1(9jYSOD-K<X&TS|V9S-ps$PiVmen(~12rnmdYlPbom^~hzygoP`9UYItVR}diH6~!~5GRWmOA-JDjO9lw'
    'Mt?^ZZ&gf#%4Z<?0OB-|0j+p_M&;E=WC(L>1!F7<cA4O?Fm--QI8pO|e<}af%~qY1A4NJpvr<c*vpO$jN^;*%3RNkrt-32_ANj4}'
    'V}8ZHXP2vS{l7|}OA#Ye@JP(ujQEhFpXPoPh#5IjjxO$G{6ZZLA}_6itdmVD4-@ujrO~_w^6pkA-FS3t&Vsq8Mt}#d#qA)BE~761'
    'r(5{BJOYUU$3dFjG%qL@d~n_d1C^<nxQzlD#pvi6xnMxGirrv>r9_k3wc2U1+NyPD0|t;|u0;eVwKjb`EZ2{80tp2|bctcQ^iW;g'
    '@#~f}gysP&p%G#$Erb{0?>Bb5Yb=eU*@{2`c=Rn%bC4l161@une2@ja52TgVP|~6DUt}r!0n^<I*}ue)qNnkVa|S&HktKmgQb%H+'
    '>01trs-{r)N1>}9`yKoW=2I}kgu6@YSXo{f&<-K2TF+O@H*<39I@Cg6oLN)l1U4If3JqG>CugwM^eX7^aoT~g_IWA`=&%EIk<Z?^'
    'AT1*7+dOFdJTDAS3z!yH%i89UpPY#voCh*t&cZEuLe@E)yKWdxQ06-CT^^_We|37CO7mOL7XNb%#1*WB571FH!BINYY1E7LBqUVB'
    'b|7!4=p)iqEJBZz+dv48Ly86WgCU{nRSb#pgGyueNfXmlUZI8Zg$hjHOkKg9(I6|TTaNZP+A{z=VWT0X@)NmZDmagRIN~y&jbWF2'
    'h`5pC)(-@jPG-wN(u{Iuuzs>X>}21@Q&!#C(RbB4%*<M@=KYg3;b1u!z7F_veY%OPLzu*>(25TJ(Ri4x+PG=Y6A9e9lk5_V`QajY'
    'sbMcu$g|^T4YO7LKA-VJSqzoqh^TRGBgvoK%BWC<xHkk@pwV?3sKspUJ#aGzR(LSH+uJrqN@t|5@y?DZs^maxY*+HNH6Yl_YHaQt'
    'umujlNf}#ZIhm~rh!}QUnES5@Mgy=1q4BZR1N-3-IE$d{VZ4xflRHui9Y+?R6>(mCjbU*M#EjG`5IzSk7DfKnvjYs5sZ0t7br0ZK'
    '-71TGad{oG5X68RCF28B`DIX#5lGBuXNo_TiM&Jl`WU*uMg`~|BiM8w4}TaQ4-ZfGIl?j1+53mDrCugox~-##`^+&;&Ep7T1@f(%'
    'V!BvN#&3u|A!F@(k~YBN;tQD~x9^YlU;H>EUHWS$d|(0luKLHfe!Y=A%<?@M{^#q*yLzRNE{mp1*A;RnD_4qaZ<w%bjpsx4cGAI}'
    'f@s&!?iK_)W@pDl$4WQb>%r@{B%TM$^WmYGUPNH<X2Q1{v|oKjz#SHP?}FSmwaOK!C7<aGE9jQ==~cs~&#f(|$h1|{VST0dIk}g!'
    'XXou~H$e83@$ml&c2$McyLT~^$O!D%nut3R_!@w@*y*7=wznBepNRWwdOaeBWe)<j{z{BRc|21;)85QJMWVv#xe@ZTi)LVFJa=X~'
    'x!5YN^KZWW4iTg^Z(HoxnvX-ym)>f5wfTFxxcghz#fS0aO;Ij4`e)nEzdMh4{c2Y};)0l5Ra!G(W4Iv!knZ#Qi#=3Utq}<jg&y$~'
    'c=Hl&imWzZ<(cMHKa`IhT?f&%5b_B`)&zRttlr;nAWR?kWgNoyG@9XPq4rh_6I4xbVpWeQj!^B=dhw^-Js!?~viov4IvMV1=U0q$'
    '2-+HQc3^o~Q7C86D}p(@WwZ?ZJ`<p=G%QY7m7hx{taWgd<+7N`42(FV6c7WGTwvcs2TWv(@(9umU#_^`Oy?IOZ~}okX)HL4a3><9'
    'vYIZ;_PmAxaB9!NWmJjPS6U5T<LB_%fgu9Ca63F!-{TpesIRy&qPkt28Ue~5xhcnKUlhDlQaM`AW2AehyT?BcPi3jFUYN34e3ru?'
    'Mjwb#sA3hOr`F{i&+OnB*1;u&g6hMks<yJ4lLWvzL<ZAHXCVb?!zgLy$)yvRMpXh+H<S~g+=wLO&~7dvZxw`$r9j~Vvst1E7O7C+'
    'H3c3oaB~~#B%*jJ?>GFvXKC-iUqR?gpkQc0LWWTTNaTzhB?m`U1&P4HQUC$kdI3k!QZm{qyKm9JQD<uwjT<J9VBjU)Kti_<f-MoT'
    'BO00UArrol`5rXg8`+_h(5e)ht{)t15^JO=rVe=1xH19jj3Omu<Hdy%>X;;h^q!4qJaK5Cw(c1z6e)HmFf7$ZXmz%a-3%p!zd46T'
    't#*%osrpQZpAZ~_$$@Ig>ffmqr*OR$aW&E0H*wcZ2Nk%STU}T*;mcpoeG99eS^~^D?_4p$8srZ|wIH}#Wv=snFBo0rvxPTD-b^A2'
    '$$le>iOG4mqL2(J*}zLxkaUeZ*h>1p4-4NJY}b;PHp)x^7wQR^v&-mgz8qb!^K>L&Q-pmIDNASF%PON!09rYvGJUM;cFF8Xb+3&<'
    'MDyUHarJJw1Wi$-0nVTcK<k1AKq?&9XiFZN`d*Z|E|*ZwQ*XRlOn3!sdcKo2I%^{1K<KIIB7jU6#l>neU5-Ei^#{yKRe(8Opn#t}'
    'XfAO}e%`xYC=nCnOmN2|0P0_jG7b>iRthrw^yqV6EfO9SuL*eE>tEJ10(T)iFlhS2qoqF(O!@=iqd#t7bg2zUeL^mq#{D9@ku=;W'
    'Ubh?+VFW=cRik9&?*t>@ONIT86AUEIHl#RXU#3!hf+v51Cx7hl<kgz?_TXoTPd=pKlUFe`n!V%Ufru498NC>u4)@Z~$<yK#yMZQ8'
    '?6V78^29FNgOWGvuni)4Vvp_N$P+tki$$K;T`M5+#J<*!LY^K?{0Je)-P_(8p~wSwa(BI1?~q^@E>;9WAZ+_1LA+_0=&l5lvC%EL'
    'gal!{;<_~4-y`Ax1~Dal7yxFMGh%UE;@IHG%o*<j-n8`SVc0&+nQ=o3EUSPM+2tDpR!3MOT^uX-xS!&K$}^aY<97iCy>tz{4hGhA'
    '0KE=5(96+yPW7L|Q0x~H$K4e;r^&4M`G})K!w)1dJ$=Yc=X~R11w|b{{%4KoZrx-#p83diN>D)E<5UcMcV9Dg1Mtofzc-E4O&sIh'
    '1XEYYw=J;U1=2FN{X{h3^v*(>uRhoZz};1zzwZ5poh9sZRn44pahH|X9JKcxTaOp3X>I_OlfTW`3A4!GEb`lH^JD1<$ZnY6C!2yu'
    'B{1PEh=IPVTW#3@c|M8`|Jh={V@rDt;O|&hjnLmQVifpyiqD|!U=Pje2L$MM0#EIw0)oF&ya}B_rn?%>5KSuldw8sC#D9-XZAZ}W'
    '!SQv5{jS(R;CP$xko07aun|P0$C#>#E$6o*u8&Ix2tGGalzREh`RCaF_oA@>UE2R#TK~K#oPQQJ^^29${?7X6rNhj4?)<Z`d%v<_'
    'xqDZO`Hl65Ylq$I{GH9=bzxJuw(H&YCRg@9XU;#DHiz!lOXr{V&o{X}{2PAsS$~<^-Ougrozb(!WBt3lw#UkW#hpL64T{Oa{mYH}'
    'hlTf1>HX!-`GX@DfopF6#g^lHXWrhsy}qAJr_LXi*VZ5ITyd~J*lRC$Rv-Jr#93gM*OTek|I4DVZEAHV%*xdTH!TEkyx4h$cHoYJ'
    'Vw)%HY7>GR$Ymky<8wm|zn?G0rG#>4rrDTTrjCwT^v-rS|0m!4`?>nR|FU`hm5Yofy4#x0ndCP5Sdn)Bp+PeMpsKOI@*oMp9tCoS'
    'd!%^de)h+m>~}Cuh9Ih9iE4d?;+TH|apgTQ_X^6~P^W8+ioy}WI|+Y6k-#lJluTggZaZ|xj{3m?zZJ<CC~FXK*oUDv0X1DoZUC6d'
    'sArputL*TA;CJ_1&t0e{4h6PbLw3(V+bTHwiL#44gvaIQBXhSG-yv8ljfBYUujsRo!z4Ij9EDr$hciT7p!)y>-A0JPeEO+R0M0fY'
    'W1EhzO~Tgx1dK~TPlJUS>`|x>G>w${BC0Lx4XPoc^Fz6FhbN29d5}VCtr6AH2X-Z}<RzTL_8e@$4*tknCkfhmkVZO~eT9?m+Yshv'
    'Y^2jm!j%Yn4oR$5Vy&~};Mhl0XhnI{lhEODEi2|pW&Q+6O0reQUuDk+u*GKgJBTCyfzb4!gh9>#2zcr}X@FSv!PG&NHW0%n*NjZ8'
    '3q#whhhADL9+)Vr_G8sqEb*;fZ^|OY>M)a#xJ~JF4Zls|z!F(k9P}H&3Xdm}S3IfRVikL%v?NNO$g1~0>}1aya1Wl47-CixeM8s}'
    'l(QwaAEI?1+V>Q|BGiK&1ZNfez0dV5ViPo&B=PcgF`Zw&#TQvMA3f2KivUMWG|F0pTK7?As;4IkLserkQ?V~##;)g!<tV-#zu|ku'
    '+&90YcHrBKcrW#w1?mh~q71aNMn+%R0K-`Rf7ld8A@pd4Iszda6%|S@aca?yz&Qi>8mzCPnfKu$9{fMB77=#vfHUX@Kp^0(Vgdst'
    '29ip9gq335Ra%LUY9%)=MG%DYO|~A~aS*GCgbj+wa%)go1fd8TtipQM?>Qk)v$O9v2oP;(@grj^^?L1Ay9PDyasY(#O&yLv#AS@@'
    'A%tSG>e<>7(NpRY6B`TU08eI9s&~b$if;~`<LuUFj7<3JzajQz;J$B=PagarL=c*Bg_&OZ2NDi(umm9F_>xWZoPc3&VJOG0_5lAc'
    '06;5&XDchZDS^t&?x)N`5YpFjp<*D)k^?fPZz7no;Nzh{ba8-XeW}DjmP7tf%u4k84p~-Iz~#gVirApwJjR<70GL&?%6!>98124#'
    'b+Es;8!=|&T$7d(X*oqUKV?~=OH15fS4DVgef50yEVYw35H!4q!Z51N3Jn8!`syQ2JO&Oe2-5+g<#X84;V2O(+U|w|o{Fy92#hKT'
    'K$`#eZ0p~ihiNs1kanFoactH`U6_8L_$Y|*&6f2|*!wgTXZ@ZNmqY@a)Z2Tvd^Sa$hMd<4;z;Sn^-xoA{IriJioUGc#mHU~m0uiV'
    '0wdgR7Nwc(UG}2v8uyWK52@hSlC8>j7h{C~7eqU@X;!|z4(VFH!S3j4wdS7L-St2P1y{BOacv6Hk-9i(t2DGy@su^_8cpNgT--F?'
    'vEM$0_eLXZZ_@m>f#K%=g>kdJ9!M~N)t3tMFHF82NI7*34Issdr0LM&CP8o!#Z2)C%(&S!(bx}#3V~K00t9+SwdM&>(oup`v~59%'
    'E;@8{t)*8Pu#Z7{R6y>vN{@!k-RLqHtrC<}_k&iGgkY=nyRYCAzj`&kcEzt;jqeAvyFuf70qstZb{~k|1&H=+-6}$fWX0Mo0~CG#'
    'e~_%-JUUBBHf-dHA?2ANwy_#qen=Oe=EiE=NTnI4eL|@+im@4l;BMmRBUODPJIFQ~`pzQD>nc!+**d1ekjIgUSYxFeACxYJX>Hsp'
    'Jo^)eQl<x$)1!BR2xtqHRsT;ckw{^-{Uc)dZopW_D%zoD4S0k=P;h<m`y&BO&^2KEZr~4UYZ{?iJ8<rmB8Fz}iBHdxvX9S=U}}x('
    '8YPL{0QgB`llBjn@D!#E4W@yN4(l)uxeNkL0i1@wT~qSK*NX1?g(0!VsXhU*J^`^lC=jc)tiJ>>)*onKtkzp~CxEP}8D^azvZi+0'
    '1te=~pY1VO8}`@+lr^=>_Nc6>J+_5qP0omHgUg!Q+1i0w8$>leA+vUd%-T2`*C0vbAq)@NIx9Gdml!~6hf5Xjv!lfthl^duXs~4L'
    '#>4PmO9JzQV&{ggoK4__k*gyOkM|+5h+#qCc))eCr#BIx*BMF<1?uJ?xnpo?lwhLS{QwW^q@_{R(MykhG~QT73ga#TpVodXX+Yp6'
    '|1h~(-Hb>NN5AvG$6iXBu)>H4RuY~!zVXRe?r9B58g@^^ZfV*Tolfo_4@(&LngGbb?3WSnL4^_w>#UYY!R)iF_;AZ)F<EA6f;Pnj'
    'L8!IWYe$K|{*H_3<f2$G%@;uZWdkiUKK*si?0&w;73gl=Nmj0IZ$&Oxc5$bml9dL^j)%J^M~D36WSVC0;5EOc*HsKux?mXu8)ggm'
    '5(npH94_Zfkr#_Q4_34S$Q5x%*=i;*h{l>$0<f=cAY4RQ?IQ9TXx~p(`F=9t`!R{ZxWtt>t9JZc9b@3eY>BPdn&Hq;x`lG6J$|&|'
    '&=y$(;&7<DMySIff)wOos*|kkz+d@$Mhy~2ASUwGjg&wnVyY{xQvlx%kci{sT_YMXWvY`9i4nl4=pY{o4miYEMNo;v#8qpBq#06j'
    '`gPcO@wb(lJL$<2FNC~56Oze%=*%!+<`WL+7l8xX8q0DmSfDZWnt}&<i)yznF+l^@fCqsC4e0caFhNNpeponAfJGV>sDAgxa6R?!'
    'II5?5%$0YaQQcm+XR>D){wL>cB;cpTFc%w0v=)fi;UE;)Qy79F3dJTNZqO98A=n%0q6_uW7c?AA$eWoy8re0K?yp)7&SHTuf^2Lc'
    '5ETfHeM&_EN<{zhAw?@;$vZQKyws~N(omB=E%eF}izC`?NUmZid`Z`XL}wa&opn7;0v{+&utpJz&?{!+C^goGL<@(IG>kpL+JIk#'
    '`|x@&+Om#AEuV3KBq@+Th=Ke;#*@{`q#uVOO+I2Q>#<S?n`&WjIpu6wu$6L~d+6Js*lzO0Th@NZP=aTWkDQHjn~l=`$wPfor+<Xn'
    'wjk$_+G2`#atp11?3d*)i(h7gf8UO+f&6M29}64B_8R)u#~$yy!ZI-%80R6{rV9Pam)t9bV4`pwJ#&NaR2pa-0o@a;Gz7<abCWBe'
    '-5n`KQOO|$iZbXWCVw$T%zhX<&jO*>A@E5++=Ayo7T31XHI}-CErR%Bh>qQ#`xwKfsJ=ocZmmrFi!s#C{^9=VzVQ3-l{nfv*nNF6'
    '9G(6&WdFN9|58%kre(2>E+ww(m9}9ABmb9>Xp0r)&yl20Uw_>QvX+*Vo+VJK0E;Q0B#e33MlqP_LJbMj5f3IwWM4oO$wKVCIv&2<'
    '_t)O&<?ivHhsTsdQHjDDgc69u@isUnP%L@?VK_D%iY?KRM+@Bw+!lb#O`tUbJ0%g*l!qzxGh_WGf69-%l#k50PWa4O4iOunzTv`?'
    '58a)?Zb=wp?t+U0cLf2vAhf#(Ko=$e7%D3i3y<f})h)pEugYr>M6hC~*Xi*t*RlIAN5jAHsEYkl7>}WslpCymhAG7pt0N8pmkKg*'
    'Snp9lC0h3}{G?d_luYF$P9hZu0z7#RmQcQ>(IiGq-m>r|%zq6pUv=!oc7bXJ(^C5jha2j}z;8?~8OT<hPlHLS`h>;-Pbw!~lk7}*'
    '@U>EDF@8tgw-ABt6S_Ak)IQM|8eU+hJ=^-X?*f>LLBkXOPUH?V(%&ZS*ygA>C}dFYaxpJUrQbO*o?*mB#KT80VtD>>PY1D7F-S2?'
    'odB&=c%A?$8XQl604?eaS)!j1%OHT<qgq5P4ERxk{xBhK)n|d7<AcAPM|p<wYww9|<Tb?k(gVtETN3SaOpG^X*ydQjT!P84A(IuY'
    'Q>N|UN%cVJGGjk+aL2O2o*j@Pi(oCS2K~0-DKA!h-S9U{{3$ove^FL3&R}Rt3f4deF)Q>k+FulsK^(V<bcJt$cwmO<fO_2@Ho67E'
    'gU0vbeUAIHz(EM;rZg}Fe}4L{y2nOV_tPEf0gS_8=^&(NWU3Mh<|xJ0(B=Ggg2h1jKq1xy$WICKcP(Rk8mvTeSaz`VW&Z$kI1tJ@'
    'CLoHp@mWp+JgUTr2w{Juiunou;{owM;spP;V(aRPn{EPP`U8)H=>Sy(0=I37jv<pz_(8U)IpuenMP4qS;7^|5Pwo-^B(VQJL+q0u'
    'Y1k+Fh17Z+ef4Vp@W)XVHcH1mY49-F4faWsj=R7=Y0__d43rkVw!uMZ(rtSzlqS8l#Y1V*XDdvUCLOLF7o}mC!4o!0XV@r>*5R7)'
    'QCjhGpBO1km+d3KN%32>fGFu$JmJ3Afx*)KdZgijQu!)LEV%#)F;^T(%fNopKD8^4bN%<n10Mr0AHa@55`CaT#ItaW6aXCVzc=>;'
    'n1ULa?lXe6;X;VuFUyUPKj61z=dMI27r2<xi3Dz?Pmm@!q)EhYgW#HAUsd2HkOOjU$R-vyB1@*?2!c5IPpf(LAXH`|R&O(ZpDzkQ'
    '1p_?skVlqm=`J<4Nby0WBhN1{R|~NxviTMJ|Ja;<y((86?&<4ddAXJ4WtQv7(8wItNHA0qt5L}hx@x!pQi%Z_a$}{G6VOcLZpyB5'
    'CP9uH!nar>B$F=|p#)v$Yk(&~`)Y(uf>NUZlaSn3ZO3cv)356-9fc;LaMyu^Ku{8jk86z>9;sL)kuk0jh=e@5U7(SKhxt%YBq&!E'
    'HT#?eP)WQ4+x&4+{MF3XWyCL;5ljO$v3q99e9U{WBj|fKIX94d!&mz!r)=5pjb0s{oa}$Uf3Sc0-)7En?}qDUT2p2|UE~*2m+<k?'
    '_q#yr>EvzUwmsPY^YCE*r=z16R#SEO^0q%55C8Kuvy=XNbo$?~xTD-9Th4Ea<>ZFjZD#AEy}jKNfr03LAkKHYG28Ahp{8t06bsD>'
    'v(|>kqRr?(U$g)F!~XEtYQ4O><%?0auDSJFKf%$^WA>ilXe=>35FAY#7?rgk(FD%b6cC!fg-^CFk!WJKw+DfviJj~nVbajY{;<F_'
    '7@stB8qfkjv1<Id3#_GU8$f6^PU;2*fAa)tqgveusLdA(W}^(68de%?HT=uo@YU%$AZ?zYZ2keEY_OwREsqC+vys$B)A@TrQ~q;H'
    '{Bxt<A@)sII5sXF={=toS2YI18T735VdL3A%(!gR&o;B?-}F6{9Ax0X&3f1K_tLZ4;~FZ@uDH{HP5vF9*x7Qjy!)E{yA)G;d%eiL'
    '((b>NXcHN`bl%QO;V0dk7VnBF?2+BFzh>Q!ME7u7y*-UP`jQB5hDEVe7Wv}x8d<W7-Y*xdzhBCK{l75fSc`o?I>IK>0Q2F1AW<*p'
    'b4%3Y;?1HczOE%+d|>u`De<=R<uymsut_Yh^BMb43--DgzbP`-nzc3M@5q?-d#^HP{XLkBnMGWSnA=<VLcBfjmxbA~Uflyu)BW0C'
    '!l9*`m-i~wynHaBYJU=2aQR}qwYAmLf+<S=z_Ge1_!#mr8|qblGnr0u{)Pc63cgg0G7hH9nV#c!8~$R#0q(b4lrG7{NH9SZdgTd2'
    '<$l9MGI6n&|0=rs<pLADQ25AiSJV7Wxx+fy|MBqXc(}KFGVFSGU=y^`s-V$b=>zary{y3>?MaB67L2`$7bL}4-lC-AmOq|FFqVEg'
    '`mfQ^52wS!QSByVcJJXS_YsoePXx$PC5LV}J3Ts5oV^(Scsv|(G?L@tNf<l}WK2&%H+=1$D7N_ZefOAM4t^fi!b@QdMfFPLNP40V'
    '{(JP(aQFBHhsk;|JRbe9`*QzafA=^zkx;B4=%LqXHorz{y_2wD43{Ym`H+N)LbzT>2sf(JPQXTSZf-cOFfvN5jsx7(ceD^Q;<|+6'
    'bvSD;M9OW8Q`O7E_8ndFAO%`Ed-w03z{QJ$2PFEvDpUU~C??lg1rYE61@wOyIvRi)Vml%LY57lMxXOT^(IOkiv;+nLRYY=`^a<Bj'
    'gHtYK9tH#Ago+i-f8_<s*xbLlL!d&HXf2awGDGoi_&Xxz@sUr5*sqn1gf&nPgxJseQ4m`6+rcR{1QnP{d9#heWeQ%RkeSGI>i@oC'
    'BzmEr<#e<lAR$`iU=T+7_0I@=mAig|pp+8M^S|~_f2#1&jHk~eSkHv@SU>+_>qcIPuwUyZUaUp^th=t2S37Yc6V}N@F{|j+(TOM!'
    'I64^qJUlQg+@oXjnLU9E<&boS-2fJphJh*1>%~SKhl~<N;)y5<h8fx32q<RYD+E4L{uBnt)Sp{NOqdvkeHrD%+?5SJca{h7xQk(8'
    '0wxT~0SOipT8D9HOnFEJ;4uT!AA`w^nF1<6b_Z3H*xO{-tPbL4T2GEa>`dv$C*x<X?cNl_(oDN7MKCpEH>5bWW}~}XYknT_t&)nC'
    'Nx2jH)_#bZ-#Q>k>o5-9IIWgZUbWgJFshqIZ|I#|jT1m9NwX0JW{eZ`V@wElX)JHmtm><C6lhGwC?|q75=hcO8wrHy;El#?c;<2R'
    '%o@dE9ldXeXXE`jJ@CjMfJk_t7#<`XQUGE2*Krq6b@XbO`d$KEK2ZDK`TWVgzeoGNn%4)h?VDTX^_uyIvC8Y{6x<?*;{Tqk@h5Bi'
    'AJQ6k&Xo`;r|CMa(z>e-EK<-$c(O_#jaBNWXN3*5s{Nz0M&Zcv^;x3-h)Cf1bUL!pzzsGWMkmYShL#lq0)qnv3TKj2<xIl2DR69G'
    'rEmt?CuFYt-Q;o9$AQcp>B3;<ZlewX%_C_+YeO|}l>7PwX->8TyM;7&z#Vp=-PL^G;vxv_+WQtkjb@QL{E&ip)I<L)fZgF^B@NTv'
    'UfyX#f)_V3Dz~F3b^mBe8(F<-(?;d5S!6_J2i*bHhakF>PL8$Ub3Y20>NwRWl<Fsx>Ms$cI<{LrL#XPXXi(Kw+{>u)lDEODPJLYH'
    '2CO={*DjE%lRIq>Q{A-7HW<~(eYOXvPVTZTI(2e~t)Qusds{m$b(1H-Cs69nK&jK0-<lAqn=^8saMX=f>m$ITUdwQxT1>6R(FG!Q'
    'qai&uIPB!jux2dmwaL2kC6tQDoh<2u>U&A-tySi<ntiPVA97xijx~yFmC~mtNVt_v33E=7IFETn`;oppj{O!kg(_VSyFc2PQ#AVp'
    'Oq2}{gvbVfG!ORmc;M>M@t~OX39BEU1L`h-Lp-Q!INX11EhBv+XlE%slU5+oy?SqFvKw7-kIYD-M!e&p6;mE`1_y1xVEz>*!AP?N'
    'eVfnjkby*=I}CXldC5s}i9BGm0n~x{lG8@o6*R)57En6kLRa$92n~-~JdJ=Kx{{EM6!NI$)D(`Qv&EEBG2`*n{ive0KIhsU=ChNw'
    'D8h9+yf5mC9hgzEzOo%vIS9?v*P`GC$GBQTbvsV4d5sP(3D#%1WX!B4<#kbJZ;IJ!GAn$7Wp=fgt9XIp=Asyni*fe;y5R6+n;aP+'
    'lc=VA-7wOt%j+yJtEwLSDQj`V2~V!Fzv#bCi)D5<UuAD+^Y`ipyfBEY+#%MvRna3@Si>pzQIEzey`dfpzqTF=zt)e1UcHaDRX9>A'
    'emvTW9pQDphO!;u4ja|(2$Q4~@Swl!wH^MRUw{U$+(BlmD<Oe3JjjoK>#l*3TFrwp<TaM`2u^huWjqMud#G9-Vb&^=K%@v*v7>4?'
    's&TL5MLYO0&(7Ce1a+;-Vnd|hZS%ua9M$aqnv*Nz0n9W#M|vP4P2cS8YO*MosyA&i-I?7Q{jr67lQVv0hgXx?c%wHkS0X<NW=@0c'
    'o{f*sQ%edcFp&QML<aIdBe2tgp8@puX?5r!7C75>lJXySvS&z4pFV^n$DVsg$lk?HQh#Pf$A<c@|5Vn49Dx5+*25Ch1C{k?U6W!h'
    'wLM}-ZAyU;pr&4zMLmEs;$aGTK<9Z!#XG`deAt2=P&6m4SO@fFv;c>D)IXKtc;uxx4EMrkU5rD!5ciJQCO-B3&b0a&wKTS$N?knS'
    'QWw=MKNYuVRop_dG!oY=M$Wo!`2=O_$Z8a<Q7MYX5rXsr9Ppxfh5_|kwK{(HEd&TpE#IO2u_IlfV^sTMi2(VND+C%JeZmb_DiCdY'
    'zg$#~-%!y4Th4=|hZ__k-#F5!%rZmZm-4H-`HKC&+$a4YJon@JHZ<ScSilDbmAyB7`Tg+4i{XpWfBiH({b_it{Btjdho?Pa9zE`N'
    'd4ghxNPW@p>7f08&*15_J4mHuqrmCNC8G-n^_n#24#W+w-}Ue|Rc2eh<gZHzu()<HvY%nsW3vO3Bc4g?Y$y8`E(KEc%oHK#tN~1!'
    'C#lF$UvYniuexo`7u<vjF6GZq2fS4x`zm|B-Htzhb)fd{A+vIK4@Q-}J7Q-74<k7|5y2y*GXW_V!cR@T4J*q^8g7`G!~gqjwwv9~'
    '%O(5&&G%e3s5@~P$d}A&VFzS3&dcio^u07*-(OEIuVoP;rOK=2R%Y)f%WL*`Q8TK5Xz*8fcCqHK6<Gy!mJL7T{1o1XzUaM}&;CVt'
    '#du&Y6FcLczj$Y7ir4dsC`WqOf^HMV&4{;@hYgdNgpilM{a;q!JbV7T9)=Bwg#cO<Z3nz-2%0k#w^iHhQ_6l2`_*C}Z+o7I*6wd$'
    'd+cF2p6Irc{=jMv$vySz=;W0B|IG5jTnIt71<<6aR<(Wk5YrM?qfKUH$?oe@?lSF^QG!lw!YsbsT)nr&G*-!#%|`EHwd{ofEs+n)'
    'd9&}>mTvape9`Q?8#Zs;HQngrLaNqgA9E*Lgg`$q|GqlV%Mn`v$?Cwqd!-z=(bXs`oGFIC;8CJA$(n2QW&>=l*#p|WBr9^m0fvq1'
    'x7n+F!DMk=Ect!=>se9qS5?5QDlq~~8acC{c#LYcoC`Z@RxqOFQaVMlT-*<V>Y4_P)pE{^Ct15iQ(<gP7Q7l{aaoMTBbhSKwh%HH'
    'b=(+J1{t%l_#rthmOT71yXJ9%Wx?YS7uf~B*D_0zS7*J=FF9cQ0wct>7yIU47}K-WqVyja^?yn}BPp4Ys5i;xi{_i!V66U9ex;cG'
    '<znlre$X>zF7H4yT4BoAX$OuhZi6(wD}^Mw^=2_&-EKVZH&7zY_PdNf-rcKJSqD4*%hqYIg~XSOt<J#rN!838d;Glzb0yHw&T*vk'
    '<S05ztWlWrKI+o$(cW_rK=Bx)IsdGhS)2d{Wsde5o8HiefeFWE6@xvuT!LVKB*61@u=60$IaFOR0&tFv9ELSVVk$64Yy{Ap24<cB'
    'WS-{#5BdHH;N=8Ie;l;DkM$k}E2niI11XR7PkHr7;)L+pf$&5HBM-cF^qg}mwr*83m{zqF{0!f!jd&plpTLGT3p}mNr(v-F`Vj2|'
    'E!}%HK}Dc+YC9R2in*N-^ab#qrO*VX9mSGQMrX$X)rqL=0RnV1c0g#K(AOy=;2wu4S1lq37XEgZ@NRd0Mn3G^IJooZ03hJme{5`Z'
    '8&}=n3`x_)><%z_#7w4z7M#P2k4+xMC0`RJIS|RbHXQQi$vaPA<YWu4TO@8{c_d?T<NF{y{3kSS8X7lz(xf0(o3ooX9B6K_@mQU7'
    'hg+==nhL7RKt%HtQvF+NokW3Qiz_E~`<!4oK{ZW0A4h&4JhpV8&$v*goIy>8kUMsj%+ju&>d{W5ohKVpu34S|rM|t+%Tay#hmkbm'
    '>VS65gEfOWV!uI}I_vwUCzoH)%p18W9j;R2TgjJJo1P?;gx?D^$0A#IzXwKVKwLrI;P5g^U=o-`(5i(r0<2vmX948`V*%RgMPIr`'
    'my3B>Dh)3baVA1jYAvJ*wAMjUh{ARXNK+)I0~#~jtFDkx)`^vE!XF@Bao^gm<BIP;uv)5B631QvItc*&#KCsrii8%EL4X%Z_Jal7'
    '_audhd4vJa27hB4#G^8uDG5K&p=yxiG=XAa?cxv3`a&yRIr?2^l2R09jBLLfmN7Lf@-wT$A-N~a*#viF)iAJjRY3K+LCj%|o_IWj'
    'YNn)X^R*OCp;jb`*EV@7Nb*#WBzr6cNdkyxpJOqSeOfUR(`3>dwkSl>=>5N&Y9!6N?xG|~v!2`6C27@fo8lzRI&NQ~q*=dh%ak<h'
    'wN<T>W?inmU`gZXo~NoMomDMqxEj|~x}+sHYpGuna@KTIJf!(Xc-$34nvd(Tl@V#SFxOm5Bz#kBSIwi@fFHV~NAm^uxaxW|lRmBL'
    'EtRwN%RE{ox0SewMI4%mI$na8!qNIg94y(}O1!Nqr!*6KT9<1nxYGFqks0Y|+VHn{lI=-&Ta5PS2^DICOc#bgmsFU?Lr$SB74I{&'
    '8jsh~k%{F4uE)-XKGh4r@EAiQ3^<e@Pw^knPmdP<A+Jn)hG{Dl4x>(8V_`0+YYpKggg{gVi+tcLorNFh0$FTO{SCsnXpe&l4}``v'
    'MeC3d-U#(GZyG35gz!17%2Im`kfH^w*zUT+^7AQz(x#LP9HIW16;PqQZ6UQ(A|F?URUj3-zM?9Mt3hV5rAD9t1qK2er79B=F10de'
    'v%)UKrOcXGyvuprvgzHHQTBx6*yvqTl|HHXoA7Qn#V)G)90Xgj%l5^5p^=&;%T-;G<zha2lj)mzCiW;sJ=9ncwri(s5sSG@Gt(m='
    'e-74kF{-ObF8Ksop9hPxR3%~L?DBMXV<>vg-8wDA@+{oI)dgDas|pLgDb`Sd1@Ej;^%a~P7+-F`XoBzh9Kf6QwAoe^;@R;}cmWm?'
    '7v0N9zI&pwAw7V0S-nJW!={B;(uObJlF`w3Q=G+}`7Y|Qqz&`lYO&yK)e)YY&gkM!ric7$SD|QBdt%$k0}1CPRe5US+*4G6f-t5D'
    '8mbp#lDTB3yO0fBS;jPKp_Y%SybMze7t_Lsbu&o(t8r3@bZ)`Oz+}J(MRk9yUfA6qbcCb)fd{&om?bjR7yPM4G~MR2ntc>uiVDY4'
    'pJBe3a1;j^!69kS#b3H{pI0wjbOL}q_)5+Lp`A4~6uKO^LC;v9_(3(3)DPt3Qd`&a-AA)$#17a%ZXL1!qenXm<3NLMKw%r)82SKQ'
    'Lp7S;W}8j_(*&MxWv><-p0be2SKL8v%!`b91+eZUtvPtAphP{zo+>D14_`s4Q30T}R84{^0Hst)l168j#gT|En+K_vbP_JdD%T?<'
    't=8p~lBM#n6_z6G(uyqsmNQyx$uxS!MNUE>(Lb86mT%^ik2<c=Waz2&muU(rMHz|vc~xp+W@hm&pDoQIn)g$$2{XfW6(^FosD+-e'
    ')L5hZ6Rp1)imJYM#38XxPBHw(-tb`e`=jGs4G0u7I!UFa-09nf=1z<+US<lFg_kPzRJW>b`3UM({VA)I&gR2bu3F^pM^Hg3S$^u='
    'Zw!>2;svJ8(JEIF9MPHqN<k?aJxX;9>$VOS?+_r?XlaiHuk()o9Ip7mOLLeTeaBEnaHWo5B@cO*+-J82?sM6lF0bdSH`iaEivPnk'
    'u7n4c<zBKJ1rs(etM9LiS;nul<?3R-7*A&6nMX*SUvW?@;aPq66}5;r$HjDVGvOWI<UCbakk|@=&JpXV8Pc)7!!^D<u9SE}sJ*>#'
    'lQ2j*8#GiIB9hWP=rsh&704NNpMT7rZHK!u*L4EOZ?y-{;_di<+Xh$hFV3UE8Q})jc3k7AOi_oc6?8SScu<Trsf6LOBd-=$gge3j'
    'T}`?{lcWVmT4}%dw^4!F>X*(<RbppvcyhA;^N_Rl`eZoj5h(~j=9jzshw8(oV+p`bht~phjJgvK9F3H@PMqV^xed;#sjp%~wA6qa'
    'E8aQ*cUvw6Jrw>w4u^ZEN5?6H5)~labKksUfCY>6vEKW^sGh+r=EaSG>%V0;cy>x(<d<*X=Zi5!K_U9zE{b=P`Krw10WXbac9ze^'
    'Q(gmU#v4JOn^76JdCB@J*g?CMy_gHTeOv+Wapz~TfX?>HfcYb8zcf1fodOE%6wQnpBZHodcL|g};1<t(yt*uegp_&1<i!miv6i+_'
    'YfIWUJj{}rS6aZTR>JM|f<Hv_8%dFm5gNB9>m$W;crBVj3RncQ=z2CQu?z@p_1!AexF6O$wV}VYkT0iwqcqH*NBCS?Q&au5SW>a?'
    'LuMm51JQDe=*x7ZtY+lFf^gEt%52sb`P6cobaxrCFT&YJ7>42CATVz<kJF~&VEfyTz&EK5sC8A36HTcLT7C3t_jq{743kq4UNrp6'
    'E_aSIBjxzd!{c7OPZ0n)f}GNX+M#Y_F82GU;OQT#Jqg|Z_?cR+F0a`&H^kg;v*Uv6k;|p5cB8bfIx0ojY3O51b9~KR(b9nv7{_!j'
    'B8by(hW)07lN!{Ba~8L8sJEbPYb4?J=h3T;Ef&1+p=lh4jM%79nqCx5VK(fV9iZ3q#YjHWSH^608b&Vp*4M_#xzUSV(%gP2S7P&%'
    'v+d32=kafhfi%9qseV&xGKop;ZJh0H{!hO7_jC1se<}ZE^ZeK6gWo^<6fV%@jdsw%H6_Ass(-=|3Zbl0#1^xclUE~(u>G2`FQwa<'
    '?eL~<b3HxSJ>LI8AvWqGvZ=~VtyXpNdhe&v?n#?&#jP^M0ZO#}Np^ofc*OD>YhIm|CC@*qPFi(Fhd%FZn3uWiFMW2s<H1#=6I!mi'
    'Y{IT+;|ViW*i~6QNr<aj#Z!<2Wez9+Auf%{m=nmCCWXMMKW7&L^VHWWpK|VRG+l%bU}~@>Xb+X2<cY^pqFRxnq&lN5?$+<LZFr99'
    'v+REd|GvG&kFV#?DCbwo8Af71;Vf%#o;5tv2<KX>v#mBSlMXDp*+?|KlHOS8wm4x~H?+yAcKO;La!g@sHxbc`kqvsSS6_T==`SU%'
    'OcfGSNlzt}L*Zoqe}*qq#%e=G*h;en!geYOf*h_IDeIvG@+vA{3y<aBF@*~0R*S72>t8_YDu#atFHh-JATqsRu$yV8@-~4EBjH}!'
    '(Y~Xgpu@EYiCDOgs63$!$G(l>D%i93&}9xuj@7kRI;3)NFU1ZMnfWa09R}+h3X@8nWG$-vRfgGpR_2pOa%<k}ll@+q*LvU!sU&D+'
    '+K=iK{D-ef2xWb)u_|G5yuC1hAxc=#{o^W7*g?A5H(S{cY8S|mK!qhy!)^ee68d9hhKa0?uWclb%y<LsG_wt<E|Zp`-Lk5TYqaZs'
    'LtWXH37$A*(-hfxeo7@4o{oj3_kFN5&uFe})yP0pyQI{*Dm67iTeVA~ZKO7;OhA?B4s=kBG0Z24Ry8Ji5}d)Qy3lypEhYzEoAxPN'
    'yLuP@sop^BO21TzqGR^cWO)}%$Wk1tYq)=}F-FiVk4Kj@N=)Z*`~5OfdL}Z&OEC-AXhKtS;1X|j!ig<uFg6PjV>BB_s#iSyC*U(d'
    '(}1LNa7^qxoDLM|e`hC@uWvGf=1nJyN^*?l*u=a7hM6@;8ft<xW4!f620}a&%3;u{i{)xiXZgc!Am}u!Qek`rWz)nquka8vn+&iN'
    '6Lc9lbWxv7>RpC#0LL!C-~mh^Ppl|sk(a?h;k+3)ND0V)@ywr4_6ro<bFso94o5^6Yj5xP=;S0GpbW?G5?)(_X(mW|3G|p+rCZep'
    'GV(US^g^hz9%Vn+S8+IfkDzd%ah$^?)sk{$z#JLSzfI1G0oH3sLApr-M~9>Rlac97CTr$Elz$>q$3G2EkB&uv-_bE+MrXhqT=s~u'
    'u?SOihI+3LPhP)zb##0>d@(YlC8OqlI68hAn?kX{d<78*lP7M-NZ3O#+@asCz9By2ta*A&mJIQdW{Jrh8b5q=M_{@FVbkGzD6)O3'
    '`yb+g3tc}ElGQa3aeapl>j;;;O_0$fs-_75Q@vfx-%U#CJL&2nr3)WBHN4qv2UC-a69Afv1ujFu%AbHL*pM-r@D{1wA&o8QsvP?b'
    '64-15#Or~)LIPe9$W*UZIzk3;h(KgQPngE@CCy65VF|EHg`9Zw-Lu`BXW+dv{?=(71iLT(w7bWVp796I_+ux$G*bL|+kw>rz;Y+*'
    'Ph58<>&>9fOxBk{T^V`O4cx70Z@B=}J4K5k8Z=F-N7f4M#Vi8+PIxIJz`iGanDjE%DO|j-dMK}8mXbmgS?JLS(CFvwL8;DC0i%p>'
    ';c-H*W8^^s=gpc22|{VL8>ChF#Kvoiy$Z(A{IJ&(=hk^n#qh1}>G{+w$L?^Al;KD?SHTxJvwp}%{BhX@8HKi<*Uvc&Zp{IJoFUtY'
    ')qc5@l8qn#q~8|X`bCvjtx&GDIkW$w%wz%ZVhrM2yOnwr4s!jhs(xtos_K;sN_kVQk4A1Q%YT6D2|7Y;m#S(3Y%RTod>}Nv`~&q-'
    ';a8E^yHohc_y4rBV~B!=CRVlQ8^Ry3U!cd_RPkK|k2_L!=RU_RHhJo}!<ykyk6UeK81hvSLy-c-r)No!_2>1D)cYbzk*N0FYJ2Ct'
    'ql#-;YlVBj)n*GZt^Kson_Ga!HzplHiO{3D_}cX-C;>fIN*K0HR4YJEb<rY!eI=HA0Ba;+XM%oR2N*dst83HNRb3ZK9r0{1@^Lvt'
    'yxIo5Dh($p;kkJa5J7QapiyMkPf-?D9?~rc2Fhq9(Fs)2N}|K8=wczlDRdE@kto8`lwPSy@r-UnDV~ui(9@KdRcI?lLZR6IYBFQj'
    'v}smW%cyDt*GDv~3t@ffYA|N~uhGxLWB!uk6c-akR<@z4C{F*k{G}Ui`6s8TDqQ2XRSyTw>qYgp<CU(liN2pN-j=sH7@?kA{lTUd'
    'tjRf^U#`TG@1k3iSg==huYw#f>Ajl7D7|(u(wbDPW-CvO9r5xG?K`!o1^d02kM9_<tM+|Xl!E;kl}1|kh*m9e`dm(y(+*aTBom&+'
    'e8!F!<1#lA7b9Xt<7Ty6us%B~UR+sBDMf#6TPjE&aK9vU6}Wf03s1)`-{zAA+(m;G2oR-lQTcVd=ENbKAd`Y)5a(dU;!YPV-fKro'
    '76?<nm+?SR@vR0jliv3Sn4@sd>lj|w8zMwJovVA4cIT_;c2V3+%7R<im(!KFPX%jzr^`CpLqq=7EA>#n9f|&Lt9)8taXOZIh<G|z'
    '>y<UqWk+HzKJdW#HHa7^oW{+1MGJJ-kys&qIua~SI+dgK3K#6KBk|V3e7X~zW7Cn4V;wZ(ZoL8zblcUcHbW;39vO>Mt)QxSjn3A4'
    'gHD5^NO!)cT&v=*TdmpgmJ!q^K6BlVIsUTMZ_AE1W~fhO8zxA&3J6ZSv<DHHX}Y2blb%o_oM38-J{#@i1BYG{b!h`8arwZUIPRMk'
    '`vi~zEE}52Ks5GO0iy9e2@pjbOjUTrHu$Dj{T_2qc?2vURFd?|)y+-5xbu-fKp+KhjyjnXAOaAI_fGGhIDb&&WJm`zVI@hw#kc}@'
    'UMsFBS_PXc{B5&Ytf=#_**b32ez#qB2&wB_fL_xbGW9Rc$L2%moEd5!1HIkj)BU}Jp~7!FJ>ES$+2?WS=8L2AfX7qPd41G3{(B?-'
    'lCF~)M1<@=|I@hOd3oyRk@Z<QdiPwdwut(XChNAYQGLcM-DkVAJDzMWO40L~tpBQ*?dj~@J>7q%CTdemRCdFNPBxj?ZZpMLCK=1F'
    '7V{e&6UmnA_-?bZd9B(g`m@RvwxtEQYm;Ox{<fO1ab)?D?J^FivV1@1l9`EZl~wfhW3>WtD8_FJUNEwj|1KZ!_x%6a(|<m_o|KuG'
    'C|UjF@aR;@U^8Ru>Sn&=l}f5`@tWO%ZZ(;`<LD7L6R`rp23N%*6FZpyQ2kwQ#Ox}+T&@^pu{-M@tAOmx+Ho~mwcE6?HdP!&rokJ$'
    'hE*6sCc+TvishSGSxlKM*)4DOwyYsHY7!#UAUjb32-!;!fM9mOw@_xj)^8aLsfr*)3#*eBv7rF$itEjzMoIm;^_qLS{B^E_Ou@KP'
    'J4TMw6ByKK2U>tJLciH*5OL8~b|M<$&-L!?wG07Ss}N<71}ePNXpK%}_ou3kx~>$hF}Gb&DzckWADTzTI)x^~Wl)*PxS6h3(JS7m'
    'jNxYb<aV_LM`%Xk`)D|gM;wmzL;|%Do<^c}EjJm<XWy!n194I?&ACD1u%c{$F7fQVPiAmBl$)?^WgeqSSCe)U4sG4)&TjGy3&HA2'
    'zUrH7PnZC&d3<;XS4kymDBLO9j0K|Kl`vGR)`Ri~!%MxgF0%a>(P63iBq7_0sC@aif-yDWxw68zu~HQ}K)iciBi`|<%ci+znrW?j'
    'i$c~l-ofpnhvTUje&Bl~w-L$@3_|B90CpSh=}QKyLqXwKZwl+r*f1D6T%>V(6=rUXYSk_ZX4>=5Jo86hZaFt^XY=>7RL#e?H(@H9'
    'C6IX<QT4VS87ZAu=VOHjZYekf?83Q2EA}DBf%@r7P4OlrR@1Pt0?wz@RB;MdL`bawSNETCPEHjMKYqfXr<8u#?fuOJ#QIP-iqQ}I'
    'hr0*7*g)^g$y9IVBJ8gR378)<v&|a$w|?i%jCWq?2Fvyzx3LrrNn5Ku1V!lE|NM=Fx_hzDZ{xcMBX$cvP<Qj5X9vXkHDBcA^?9`@'
    'o{X|D#V9j3;$tz-pb(M=u*E>paI35bhSWY;YEPEh7jLPd=SmCfYyZjm@~tnmtsM*k{@0*8&(ans`U!8qPZwJiMUhK1PZY=!plyd('
    'CC1YzAMvIbP!zGG1B>?mY-QiCCev{?o-E`msxkyG@1*Hkb5<FKq6kKJ7OjRy@?6^RtZu_b760w5nK5MnM`&)g*rbn(tDKq4m;vPY'
    '%PrjcK8z{AxdbLsg#c8cAeKLuKmWhar*92X|7!Gfxmxg&s(M`89M#+S`8H?UUHw*Wix(39%75-Qk+PM)+o1rusfZGAa7smZgLXkz'
    'qVqSj!(>o$mTmEYoi*cP>?WeSOQhyw8v(+Cmq?0T>@5|!{$DK$@$P?l$F!rm?_CspJ@Z_7#`<KooQtRlb|srs@ex}dkV?%e8<0J1'
    '^wNHYz)UO${hzarkm=bm?H#wR#o5jVTGOj;1ULCAJFB`mr&ai?7izFyL-_-p@?Q!4S<CRZUMz}uvE`G%|6#?W*kLDIp{tZI^VNje'
    'zwqJ%{2Z#s)8`dMzX@DA9TgIS2i6mVp}8VK{t1(dRFxAWY13<9YWpbs>~FIpS+$96Lb*R@^D*11q9FBk{;sHxAgRi@^k;MZaeV@6'
    'j5}$z$dIAi#eBTt7t5Rc!{o-@-W4jI3Z$_?RiQJBsEp3(22gdTN<dgS_8oSNE!c5y2>e(7s5(o<miDxz`Og@m_(lovlgbmom)?p3'
    '>C2uk)EVR=@d$i4Az!J#4Ott@9Z<in>eWP?)og3sGpxF)>w-Cl$Vd$eAG&sQp|V4y4P4BWIWBT^xYtZ9BX-tXQm9mrKoE1Z(zf@e'
    '&uLV@yPKg>REV*rEf17{R5%zmnjQx)6v0gKVuQ8=VwaQH(zjQ<>-(v>;>!q<I>p@xeYcg5JwR>!BU+<nSu7@^xRU!N442)|1?}B3'
    'snBpvff=CHS6T045BSs8Uzx_o%0t;Aaj4pu*+R&|z6@VtJsvn-%XD(FRbJ=ceES_(A5jW_i`~YUBEdwqT3&7bJ}#~P)^+h=%x<IX'
    'l<l8wKmYC=#fH?SY`JHr08j%Fh(|b-1r2Gbwo2IHL-aNU*MJU?Qp(x4U0|%p@k5WD4wKkwz_!w-d2nGLp8m~uAAx5xXbbA!Apaq-'
    '7+{0aUBo^yp|=}kaUdorl&hgKK$E+`ZR?PWvn>9$;zRCjXJ@ea)ap4JE|`ZLYTEXIWG<$?35%3-w^LS2?0upP`L>buSp5uq%Ph`m'
    'p_9^}&k>Q}O9(LNahAgE4CrHR+}48$f6C1nLNA|^3iJJ8CworYe`1|9aI;sQ&e83nC_b=zDVrer=d<E{D;NDgW;K8=z1qLq%Jy_9'
    '{h#^Oi2dL96J9=Usk31CHU5B`k5g`CWgHr@JD0WvPj5MM^#LjD1yxJe_IgYI(q!hG%G*8^z1of9cXCX$S8~<92ZCNDgI(M$ZX8^s'
    'qON#daBM)hB|<Te$f5FT@?hv_8yVfUo5eDNzmg<lRS9&))<}?wR@O9&?Z$#OI6)M(k`z5k3DL2#V!Da!P#H2(xH?Zp_XI{RsN5Nu'
    'P!fz>NR(3`VKXY5SHr^>`-eYvDjGZ+NQn!Q&ih=3Fe!$D@)1<d=xM8Vx`MeLyxoOSMYq7YEDyFU5{OkSx`j-D+E%Vk0j;=zi`v(e'
    ';bNhLCb$xBSOeKp!U0PQu%~Xt!9Ka=jyz_R*qO+XxGv`N=|8Tx0!ZmP&o8w~l4V!G2dHWSoD9~-brzZJk!_S)we1{><{@kK>O4p^'
    'thmxTt*=q>l@=8xthz0V&U)&$_)~nAUXF#jhx$>Mw_XGr=!H0qj~2LKUDT;*C>Z$=2u)664VUUo1~Afn;UgCbiXcLlc6d4|cDv^%'
    'NxJp}lN$Deo<B%Y7gy{1wOgS0GIN3(mZhoe7P~iSt<VhINhB8DT4UG{&hM-4O7raYb(CO9tdc@6yYf^d<ufRfBEUkLtx#umsbwpV'
    'j*W!6D}e=w)mjPEI{7oL)`_mbviH;OzCg`5IX!;8ryw-I`X&U#HS5^y678)DK{2p6>z9QDw7^g-OFyAckAIsmB01xnA#oeB2Ks?M'
    'd?;A!*ARC&^c^6N#_w{0Ss>oflKTwF66y11GMn72ZX}mnnc&ywZ)gRJ`74FMr%LhBn{O0llNW}+7mK;ZAe)pD<V2~K2Kfw6Xm;5b'
    'f@Y@;lo~0qGF2*AyS`ITOdow3>`s0$LP;8^clH);33B&B^ea56#o`^C{da`}cjscP8S%C?YMu9^P8-c_2)B$K-u!=Vc?fiT!DN#$'
    'Tg=Q*-~p)$L9h706GkRW0Tfm6S4qv04mV{+)Gd>$O4JY$uJ7~3f|)|<p^Fc0E&z#Gi?0{OyGilB;(f2;Sgx500q>%C!wbK1ww$aG'
    '8y!YlGc{tI0(8pC{HEB{{v2DVS`Ss<6dx|9t1)9DpDfDk{dK{<FDA=t&c5h|3F^(9NsouuU)*K+EYp(FtJ2JMR1X*fHVUqA3MQ6$'
    'DZsXF#E2FJ6B!Q}(I1z^ZNA`AC@+f{+g$T9WB=scGl9+w;j=AzJ1-|TY+(pVuo2W>6hM%VN!!mgx?lD4C0jg<CR6z^l8=uhIGJ%&'
    'K(-Gr#bI-Q_<zuLUIW}8)J@g|%?~2f2E31Cws!)xc7Ox+QJCmbHW5rd%B`X!^f@XHpL+~cM_h+uxj)psgKkmxr~|w=kUfZ@0H&Vx'
    'S38dI33aap>YgV`jA|_A_e;a_Q^P=4i7mK+S4ktVR*-dk77LhlUUnRYEeI7qTKrcte?Xq3&1Tv3G;1&l|M`KaZ}c@UR^rExvpG8l'
    'xe84gK5lYUdp|tU&Qq#YbIY1>PiMiBq-yPGaj*DGs;3CrtrEJrZLyJ{BpY1jf#mTJ3zQ6UB`ZJz{x#W1-!e-rxiv?;XLkf&in>G|'
    'G4>`AYwGyu<b-2D@4u|DpVNV+o&Y~%20?8!sRKqGpg;%J7{h#$XjNlM#k`W%UMWBjFsLiIO}DV4di$&o*Gh|9DQLo~N>bE%1_<Pd'
    's6!C<+S{~a&R?^*n~Dof(U|Rqkv#d0$sxSpys#qv-_DN1jt?E+2ta8TXGsDQGreXQPk?<Wqfb$jFf7wxpXNg8qEBTZn8HU3Zutjg'
    '2vZ>yoy<~dFj_(?N|~kGV3Mh5W$wHO8BL;U&MZtdirpnzfoC;F@UMk-WAO*42+fn>o?ZRn@aS}OIy^i9;lU!0AkqhmPMdy4va+K3'
    'ZXeL$j~-UW?!e9}uu1=EL;Ry`2sM!Fyd3HGlX^`=MsKX0pbXN8`wO$}RyN@MPWFa}yT|)Sk9<cf0o%7r-_07ifx?#(XX!>G-uvOR'
    'do4UV8=*0eHPY%mq372P*JJIc0qCbfcO<yctPqDaBXw|QYrz6v{O9Z4gZ&@&hc86n!ttx);pzU*!)jY&3s~*vAaI9n^w~gn_%5Ir'
    'n1ip^5Cq&xUSBFOZ}3!4KGB1xc?1a8zP$mwsJTEfZ6jL(m6b@7!x@UDM>tt_fgm^~9jw3b<+?$C(2+WN%O(dwq6oY10Y5mWMMt7A'
    'Jn-OQ9|fm?j^D>I9?&p|j;FRMy(4!U9Sywejhj6^4zV&&jj&wBOF}TC4htGNVOVq$N^GM0n_Kqv#bnAO;cw?<$zxmTlu-SiG9EJ|'
    'GDu*JU=q!dEZU=Jv;?xK&rBz2YqBhELeJ^op^Uzaa%y7hd53=#0Ndb@f`JV;?+^wX4X=!2VH>>R&>AK*p)W3D0H)+ke8G0JhC+C_'
    'n2>?)QeJYPXXGgD1T^G+;K3A_k9)xmF@%p?j&N|6CvcE%K`+(^2=eEqfFK9!00i-p@*Wls#EVM24>*vJ4DJgJq}zBk@w0t~1MV$I'
    '&%w(jMZsY#g~e5!KuL%v(7A;JGaBQiBZQEw&;VM9+jCNOm!C3AfZupfOSUp4pRhlg#vnaGeT1f!JiW*X_5}42V5t+R4=XqivETtX'
    'hVTW4BAD3y0AIZUk?icCkRp!;umgDEO9Sr!#N2Pye;mvsc9$bwO@UeSR#Rx0_XhGo&Yf8&rUwmzBM#~DguszNtP=zdX!&#vxDm*I'
    'Zi2jVkcPaWo_I!kyX-pmV)t}7dcm$-j~0R>rh7?%7O``#Pwdm<-EU!2sv@KOSA%9F358k($3)@;m>ayiu*`5k4}$?C3!q919~B?+'
    'o5>8m{xkwPkIjC-Dv@vbVe<4T33Sv?c%NwkLqd@OSUCV4TN5tQMAauhIF+GLt7j21W$d#4Y+ZmNT|k=<j^rmy5*(AH8gcQinAR^E'
    'CISW-lcfHt7}b(w6n!iby&YSkk?hqyRtf222RcKib(sF)s;cVkYFWzalk=GYWWt3}RWoE0dNr9A5O{@D@=TY@f_U@An|vn!rO-%f'
    'rgk?EED>bdajQ$k%3t@FJ|czzPN6@>fhpvs%BoE@Xoag$QUNp`4=#qiwAP4>VRzID8^b2m1v&=J#_j|g;bj~qgTzg@@**N;kZuDV'
    'K}b-cGhj7j>Eupjb$>7#FV_R35g+2c18LYSd9@=AmwxLp(f#+Di`zwU!{&}3^Ow_AX=bUnVJJYB&KsOO--fNG>G+zX;=^Te+Zi`L'
    'H998{G(#I+B2W(zZYJDL82z;qP9&|4^WiJ8iEDN@jIJedzk1Vy5KmhzwlJ0|nK7^AZF@y5@lwegfXEH4xd0qoWR9x4e7CF-{Zt8T'
    '8X0lYXHgRIPTUP%|MHc$r=S;NqvJ4w35GoZWe{0y3CIu7_|ITy4AI1XP1*>wRK$>nC9CNGcB%vueVzky@FUO(GYX%7hUhq*@B{@T'
    '-=SIJO;X`u%<(ug#D57+3`z)@9p0j=NilOxu<4+O)tb~|VYOD4OL#)eri6(B#&iaI{-b*aAcbW$8ZEn;oDM1_e!rSb$NF(sUCIns'
    '*I0Xj1i)?UJ}XPFqECwdaW4bgNW2XmXwo3w28i_w2eJ@?Sfbcs!7ALp`q9R%0LJhj9w&yvi5fxiwJ3o#<bvJ<D6(dWZ<9~ZWU5=6'
    'A3DL4Cj9a1REof5&zA<A%+Yijg!C~i6EIfDOTtbXDtv%GzEM_J%j6OIm(s^KI^(jMJU-~6`}jtv?CsRS;b!`ynL2q{NS-zDjuDQ{'
    '3yjrF3nHsnFm@3izHw~DI3c2Twc&(REv@o0B+U)zP<Wc4bxct5+(e4mVPU3lWO8)Ag2n2R!;wKTsEa|eAPC{TVcm#?@b*2lIY_3~'
    'P(XtoL!O9WA5_2Ms0qu-5>ACC1e)74(y9d2q2LXoV*(~M(l2g=w&`C{C2;`ShHW|z!2%#Wc-C8+{%a$W8j$2#R&9DWjXYBS=?@2O'
    '*i)t!O)|+Z1+4@pZ6(@zNw4ZgWCAk<VrrvlaWSl<=6yvKx(8Ge2UX@~DAz8ZVhMj8Rss*^O%ozSog@M8t60HXYLak-jU70jx`77='
    'nYor=7ajN_e=eB*xZ|sW2b9U7h)FB6d{IZ1bmxdv@fu^fG?>OHrXtPPn9kmKQnJ0XVCQf-c{39xvI*|eGlbF0$A8T)dBAA(KH}9r'
    'lOc;Thm_P7w*stY_EGH}npRujShIeoDRk?T07}4sl0u_f8Sn3Ux|`uNXuO3Dy3e$0panK<JW$rR>%}_r4SVrtJ|u8i`Zt{bG6B#7'
    '4W8lLd0kOs*mf^d_T+?MV3WXF3A&w}nF*`8fM2KuPt<F4fG0zyQs-g(s3}3AMVa~><)h_%G_B5Fdms2GzB`}b`#U>;p1GS;KEDAy'
    'Hjbp*%V(UVaii3M%kt*G?FAI_*k=AF%!3V~W1}7%7=%YjH>5;|ts&u%5WfDDdicmv5A~d>xO)55&csYbiYZ5znoB2`7xsR>cw64)'
    'm+gDBC<Xh}SdsuZWm=aeAxe*Jhgg#d_BNhhuEbhz+n-4&*rR}RnF%QE>vmmQl!ASNKDM;ZAQxLdmV26#E@_&6q;6_QOmek!?bQtS'
    'lj^a9yCgq8JH01(>)?(lPr+_IdzyC+?l1N*>u&>^HxBMC{!Hrh*Om7TW+(ix=?=XkcN-#^;8UcRYV1b|`iaGUo6uS{LfTwXXhUZm'
    'rhENhSrDH7Fdc^b`NFCN^6&K@U!HtmzJVr4etN3`1cH*I=O>U?40ru3^sOq`PWqCbMeOJ6CS(r-AE##x14N8VU3CU7Wi~eA(e;qi'
    '2rfm#o%o50-eFrGUEz07E?W)oJ6_W8JF2|r;m^Z^QC0E!=<wv|fM@On@H?zzWX7_(dAMCT7ZY!l*AKWcNDuI}7tx89_;A#Sj-FUi'
    'doc1?5wr`#eTMDBdwJO<+l%Xd<)zq<>wM*n*^}#i<&E2y5Bka*wl^R2nKx{I-q$-X!SY+zOK->$ypNaOhWIf_c9m}-rP@~rg>*v&'
    'G*;xpT=BjlBI*SQr(Xbmh5+^Ygdp=7BghD)U@VFH^+FkgWc(NogQoHxL-cAi8P~3ZOwq>JGBWLFd0p@vEVjBh27}<uf-b<(Wt5G6'
    'wV2-sDn2BPjq_mRI{;uaYB`qKZGQPSf5YERyMd0$r)&dc`RuM%@H!c=Y9qF~1eZ}2m(;gkII0X~iLC)+hSII~%+~~ghSE_RJessS'
    'V<#XZhd3Th5;yCVUId*c>8{%mG7A-*Mrdii8M#uE3K3F*+Rd;&A>JQs&0#8RjsL{yIBJ@X8S`Y2pV2{gLwEdzy&4U;w9{Xmgwv*6'
    'hJ88ds2FuJYj-@hLM+lzC-yRIya{&A@RAx4kDZu0)CSw;cA$!}78>(%0Ks8pdLgHBWGt`d@i=BKxE4{hXnA~1h$VOt1u>>5ODdvk'
    'HKrk?V&a!Ya2-x$l^hva(@yEC2q$sU#E%$1-igOJRTEK%ImxLH1UlKW0@v+hl^D1i#C1R|_^S!Cqai^l9%-O*WSNBB1R-&#SfO_E'
    '5XGU5i_&EsGq<|o7P75AT)8Z-^QF2wjjhX5HI(E)xyDvbyRbQX`f3V6<02uLZhcF7H;#g+$8+aR;G~T2b~cWS$#`7Mv|#Vx@b-X{'
    'X+V3-9HhNG4iduj2GJ-yH*DOBqef-0ZN)eT*NqcN-M2P!`!esE!;Ht*RRu2f?L?jqJ-pPLePUD^VH^79D<mpB6#5u<R|$0gq}WrC'
    '+GW8uMD?i9Fi`U;s&!pat#TdI7ph+y#PG$fvoN{#5q^mr*t9wg{3CJ_CEHazAd#OC#V*1GiELohx``enGJ(^(m!Lu-myNr-mvBU?'
    'sGD{dUX$q$$kg>opxid3Fjboxl)8*GOk^WoV-1WrO$#0*@)RZ8T}&Zer37duuoHYnZ^VpEF~|yc7?88T{g}a|C-|--CtJmAb`o|O'
    'v+?2-V8f0O@Y!jwCdDJrb?G(uIUOl?W;I4A>$fR0c3|}L@R%1>AV+{6rd4pW`Z^w-ygoSnEF(YhYH~mmsx|G?@<BRV_@hW1G{%7<'
    'Sm*aOzG&5eRzm}-0Nl^8g5?KV4GAnJa6f~J)G=r^tR|HS?q}5PY9_Rs>jqU2?rABss?X4FPlt;w+|&N1R(xnRRHur={R|B)9nr~9'
    ';<ZlKJgi_XidI8xR{C^J!%ePl(al1IvurTi&1huPv%UQY9m^H`IfwSf-y!I=A;njB@Iy%z&})mgZE;B1Wup*YebdsT+A{~8>EMjg'
    '3hZTbJ6>HDV}0SH2IsO>EF*C72;G0w=v!z#tRdPK>V{a)QMfN`=q<k77scg#F_z8^qqkXpQ*38^#nykj<&!wxX1jhqHU2y<mic6A'
    'HWo|%a6U8NRAu)Vj;#0<%0J+I4BS8i!3WfubG9LWc1sTQB%9Dz@)r;YPdh94HnJbvp_ynJe!R02^?P{k6>!$v-i$GsBQc-iW&DZ!'
    'wOUDGX12VSdevVWIR#xgnAAc(9iqg7{ThO@hG+^9RLZKg6zC22CmD)e{pgEP#0j?%Vj$3X#|<=&2}aT~w|~u@zkp0tv|vkVGBZyu'
    'V5nRst%fR`bm5^MQpYMgRSR5Fw)9@bt2uD{q!l67)dmtLx%{0Svxl29FGdHNyTXuO#8z4+5T?JgLv%<s5tizBV1qU4!T9SWV8VED'
    '{l1`T3$Tr_3_CJS9oq&aQCxO3%r(0>%&)FYfw_Y+g?1=~axH3hUtKXfl6AA3GE;F5i_+>1*mj0t-e&Xp_B|>|lA%x4Nq)cPK6M8d'
    'Rnw-rvTLz3Ba~foi<x5+`U1uBCa9upohN~2Mo>9`Z;D;#X{6c#E%P!o86?*snVTlL4e=7nR5m(F15s;>mkr<`r;HzAFdI8aHh@<c'
    '{+Vh(Sr|AGu(?}X)k?<*rXE0|HN+#P(qN{J1D5X&=#6X}r(s3e>Dj>t45N)ibs(ZJbU&6tw0|<yA(kkk&tUb5ukgZFfultrrktOA'
    '6QRn7P^zRcOF>lvu@-Cy9VT#UkHzrfT`_LJa;<M5My($p#`gI4*=wQvTFcK}%GPW;zgY%yFx@E1mR`LgOl2f4QH2xn9!L%%gr3@l'
    'ijSyaogv<5abrdEFF3G9p-vKDt6I%WVZKruR8ZR#xX7Zdlw-jkfmO^n6E?66aQRxHv5n=71=v!B>|-va${8F-eM$nt2ETxWuFIEt'
    '62A;BabM(IcXJo0>hU(8EF4L1q@qg=$RAiDFx_Jt2^dlXN?USISn%&4){fi*9@#sHw<Pz{I5Kz8nh;$QO#^QStqIZB10mRUkn#<='
    'XDGII5NeZ58H-FEP}`Gxj0VFFun)p7oj~`9W-EowCGO%&Cy$6Hb!q+kwzwPAU$TE?>K^XuNW<tZKHSQ*s-3{8WORVk^HA?l(1}F6'
    'lv$&;Is)E+L&c%_2q9;TIa;rbpX5JWNxdcv1QDW>W!+)|=WcZwF(#|$7CJWt<gB`yJLd-wMH`sUx|iM#m?Bp$7aLlDeek<MWisIu'
    'q@?@)<Gm;P`obW&1#>h}yL1rEfEuJEDGi9pLjyu)&w!MAGw32SX3#}u${;Z_WDrT$7$oFW3{sLE2IM4!0Wm*dfcS2-Ib8cI?Rsr^'
    'g1nnFYuWR-3dTRP(t6=NLw)UZ2ImAvLtY0*4sq{;RFURGUJkoXd~4r!C&Xre3Rtk-`5<4T2c&!8pzU=g<t{?KP0;TIo!RxB8Q)DT'
    '<P_VMYBG|w6;)%U-1y;*71;g3ooMQSmyS!%-~Ba~7+DYSBr36U9IO>j1>AFeyO294RN&Hi-~%epnKk_YFIwEkZKRz+k~8NPldd_f'
    'L$>7Z0I!&SU42(SI#+I-O(lY?5&=B3l?N1^R=kpRpu#E!T2en$XhCb|lp*WXCj~>?-f&!5dkuU+hrD8hSAIKrP2Y^TOwULzNg(;n'
    '0sZhY6+@Uw>D1_WOzE`!GP{6!h?F_>wLLE-^<hblWp?Z5_R+FYMh<2XDNfHuYal8SRf%~SJ5P8!<770DjJ3l3wbwj~00>~2k9baO'
    'l?&^y>n@P0Dp59Dm5utLO@JD|Pn{Vi72=H*9ODSgKCF3Ij0%wvAWA-lumOVw%mrwdke@ziS=C_GO|jG%^MP4tL7g%UAbCgfU>kD='
    'WLSD7e<O}t2YOp1{5c5WkdcFt+To6^Zp$TGH#f$|*qIXsCBw@m!&qdXdZ%^aS!bQ~&=^^*L0@TrRBdIJ08!OYxm7DkcWEp~^YI>A'
    'aOTeX^B_AIWLm=++XMqYKH7rt)BZtW<J7P@4%;ZdP~kVW<&*>zXIbEmkwQbMqejs{yqhur8(0yebD4cJ9jGK5BV8twGUjT~5T%5x'
    'yUE$#FE3XMe;rL&cS}Bx;Oa5T*AB31wF9K2>;NqMIzS4v4zMz+1FzO8I)o}F$6F9hTxaaaC7x15_nRYX;;QjSXNtuC)%SX8Uxsc='
    '@OM^i0mYNE-xZ%C<H$(^vIj5z#0M|iThCbHPjL9ZbD;=9dsYcgbx3}sh`Kcbs<mYwDl!h<*(`g*<J0{g_J=Qe_AoVH#ycldGFAIM'
    '38eqS?*2jbDbj6);nEg!#U|^Q$rI@zAV|u+fV4ou_R?g5HXs#0o2>f5X)jK)lya=j3IZ~J<x(DXL)!l5CRP{~Ufuw6X3M0~tK=SJ'
    '6Hor)uQ)H>2iA`;w2oinJK?FnlQQio{dH2LJ*C6;CE6SG)}larN^hN%XHV&nUYwl_)%E3+qrGQbG?CKl7FN*u-Au)nfB?{W>KPED'
    'kmsWQ4L+)^&pUuqHsh=6E-*AVXc?n?HpX$QNhBe<1+dqST41l$b{D}mvD5s5Hbs@_pNgCTt%L{0(9mEGjyO=@40n-82#wK*KN5{<'
    'tG^er=``^kmTprusB(S4DP#Z0-xg{)iT1KYACymFG~zTC>{_%OjVC3uZWd)RDkpE42&`t(%{I!%e`Uw<Y^kVK;1@vC8Cx4w^D@7w'
    'W6i;@Zt~j^5E|jMuwx<WXa}d68Qvhq?>2}8AQ-JHC+5hGeFa90hpoB<)yv?>N@Vh<j#6E*rW*!r;qAmF@c#!8Obwm'
)

def sha(b): return hashlib.sha256(b).hexdigest()
def enc(o): return json.dumps(o, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()
def need(ok, msg):
    if not ok: raise RuntimeError(msg)
def pin(p, h):
    need(p.is_file() and not p.is_symlink(), "Missing regular file: " + str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def say(x): print(x, flush=True)
def candidate_bytes():
    data=zlib.decompress(base64.b85decode(PAYLOAD))
    need(sha(data)==CANDIDATE_HASH,"Candidate payload drift")
    return data
def load_candidate(data, filename):
    ns={"__name__":"s05_r1_isolated_candidate","__file__":str(filename)}
    exec(compile(data,str(filename),"exec"),ns)
    return ns

def only_adds_spans(before, after, source):
    """All baseline data preserved, permitting exactly the new span keys in logical units."""
    byid={c["statement_evidence_id"]:c for u in source["section_evidence_units"]
          for c in u["claim_evidence"]["claim_candidates"]}
    def match(a,b):
        if isinstance(a,dict):
            if not isinstance(b,dict):return False
            extra=set(b)-set(a)
            if extra:
                if extra!={"article_start_char","article_end_char"} or "logical_claim_unit_id" not in a:return False
                c=byid.get(a.get("statement_evidence_id"))
                if c is None or any(b[k]!=c[k] for k in extra):return False
            return set(a)<=set(b) and all(match(v,b[k]) for k,v in a.items())
        if isinstance(a,list):return isinstance(b,list) and len(a)==len(b) and all(match(x,y) for x,y in zip(a,b))
        return a==b
    return match(before,after)

def extra_controls(h, ns, source, zero):
    rows=[]
    def unit(x):return x["section_evidence_units"][0]
    def claim(x):return unit(x)["claim_evidence"]["claim_candidates"][0]
    def score(x):return unit(x)["evidence_strength"]["claim_scores"][0]
    def shift(x):
        c=claim(x);c["article_start_char"]+=1;c["article_end_char"]+=1
    def shift_both(x):
        shift(x)
        c=claim(x);s=unit(x)["claim_evidence"]["statements"][0]
        s["article_start_char"]=c["article_start_char"];s["article_end_char"]=c["article_end_char"]
    def replace_flag(x):unit(x)["contradiction_analysis"]["claim_flags"][0]["evidence_strength_score"]=0.1
    variants=(
        ("positive_shifted_span",source,shift),
        ("shifted_claim_and_statement",source,shift_both),
        ("score_span_mismatch",source,lambda x:score(x).update(article_end_char=999999)),
        ("score_above_one",source,lambda x:score(x).update(evidence_strength_score=1.01)),
        ("score_nan",source,lambda x:score(x).update(evidence_strength_score=float("nan"))),
        ("score_bool",source,lambda x:score(x).update(evidence_strength_score=True)),
        ("negative_dimension",source,lambda x:score(x)["dimension_scores"].update(entity_concept_grounding=-0.1)),
        ("flag_score_mismatch",source,replace_flag),
        ("invalid_score_band",source,lambda x:score(x).update(evidence_strength_band="INVALID")),
        ("missing_zero_claim_inventory",zero,lambda x:unit(x)["claim_evidence"].pop("claim_candidates")),
        ("missing_zero_score_inventory",zero,lambda x:unit(x)["evidence_strength"].pop("claim_scores")),
        ("missing_zero_flag_inventory",zero,lambda x:unit(x)["contradiction_analysis"].pop("claim_flags")),
    )
    for name, src, mutate in variants:
        alt=copy.deepcopy(src);mutate(alt)
        _,trace,error=h["chain"](ns,alt)
        passed=error is not None and error["native_contract_rejection"]
        rows.append({"case":name,"rejected":passed,"error":error,"trace":trace})
        say("CONTROL | "+name+" | "+("REJECTED" if passed else "REVIEW"))
    # Explicit missing inventory mid-chain cannot masquerade as a legitimate empty result.
    for name, src in (("nonzero",source),("zero",zero)):
        stage=ns["build_logical_claim_units_v1"](copy.deepcopy(src))
        for k in ("logical_claim_units","logical_claim_unit_count","logical_sections"):
            alt=copy.deepcopy(stage);alt.pop(k)
            try:ns["interpret_discourse_signals_v1"](alt)
            except ns["LogicalIntelligenceError"] as exc:passed=True;error=str(exc)
            else:passed=False;error=None
            label="intermediate_"+name+"_missing_"+k
            rows.append({"case":label,"rejected":passed,"error":error})
            say("CONTROL | "+label+" | "+("REJECTED" if passed else "REVIEW"))
    return rows

def qualify(h, ns, downstream, base, authority, archive):
    baseline=json.loads(base.read("baseline_report.json"))
    need(baseline["status"]=="S05_CAPABILITY_BASELINE_RECORDED" and baseline["completed"]==39
         and baseline["s05_source_sha256"]==h["S05_HASH"] and baseline["s06_source_sha256"]==h["S06_HASH"]
         and baseline["s04_authority_sha256"]==h["REPORT_HASH"]
         and baseline["s04_installed_evidence_sha256"]==h["INSTALLED_HASH"]
         and baseline["protected_inputs_preserved"] is True and baseline["application_patches"]==0
         and baseline["production_activation"]=="NO-GO","Baseline authority")
    need(len(baseline["runs"])==40 and len(baseline["controls"])==10
         and sum(r["rejected"] for r in baseline["controls"])==8
         and len(baseline["observed_execution_defects"])==1,"Baseline findings drift")
    need(baseline["observed_execution_defects"][0]["case"]=="command","Unexpected baseline error")
    s04_index={(r["case"],r["mode"]):r for r in authority["runs"]}
    need(len(s04_index)==40,"S04 authority inventory")
    old_index={(r["case"],r["mode"]):r for r in baseline["runs"]}
    need(set(s04_index)==set(old_index),"Baseline case inventory")
    rows=[]
    for (case,mode),old in old_index.items():
        key=case+"/"+mode+".json"
        raw=base.read("inputs/"+key)
        need(sha(raw)==old["input_sha256"]==s04_index[case,mode]["output_sha256"],"Input drift "+key)
        source=json.loads(raw); before=enc(source)
        t=time.perf_counter();out,trace,error=h["chain"](ns,source);elapsed=time.perf_counter()-t
        need(error is None and out is not None,"Candidate execution: "+key+" "+str(error))
        need(enc(source)==before,"Candidate mutated input "+key)
        result=h["inspect"](source,out,downstream)
        need(result["native_certified"] and result["exact_claim_inventory"]
             and result["article_identity_preserved"] and not result["claim_identity_or_text_mismatch_ids"]
             and not result["claim_absolute_span_missing_or_changed_ids"],"Claim evidence failure "+key)
        count=result["source_claim_count"]
        if count:
            oldraw=base.read("outputs/"+key);need(sha(oldraw)==old["output_sha256"],"Baseline output drift "+key)
            need(only_adds_spans(json.loads(oldraw),out,source),"Unapproved logical output drift "+key)
            need(result["s06_intake_accepted"],"S06 non-empty intake regression "+key)
            handoff="ACCEPTED"
        else:
            need(case=="command" and mode=="native" and old["error"] is not None,"Unexpected zero case")
            need(out["logical_claim_units"]==[] and all(not out[k] for k in (
                "adjacent_relations","non_adjacent_relations","premise_conclusion_mappings",
                "qualification_mappings","exception_mappings","conditional_mappings",
                "logical_chains","logical_tension_candidates")),"Fabricated zero-claim intelligence")
            need(not result["s06_intake_accepted"] and result["s06_intake_error"]["type"]=="RelationalIntelligenceError"
                 and result["s06_intake_error"]["error"]=="Certified Logical Claim Units are required.",
                 "Unexpected zero-claim S06 boundary")
            handoff="BLOCKED_BY_EXISTING_S06_INTAKE"
        payload=enc(out);archive.writestr("outputs/"+key,payload)
        row={"case":case,"mode":mode,"input_sha256":sha(raw),"output_sha256":sha(payload),
             "claims":count,"spans_preserved":count,"stage_trace":trace,"build_seconds":elapsed,
             "s06_handoff":handoff,"summary":result["summary"]}
        if case.startswith("uucd_") and mode=="original_vocabulary":
            tracemalloc.start()
            measured,_,err=h["chain"](ns,source)
            data=enc(measured)
            _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            need(err is None and data==payload,"Measured output drift")
            row["resources"]={"json_bytes":len(payload),"traced_build_and_serialization_peak_bytes":peak}
            say(f"RESOURCE | {case} | JSON={len(payload)/1048576:.2f} MiB | peak={peak/1048576:.2f} MiB")
        rows.append(row)
        say(f"PASS | {case} | {mode} | claims/spans={count}/{count} | S06={handoff}")
    source=json.loads(base.read("inputs/engineering/original_vocabulary.json"))
    zero=json.loads(base.read("inputs/command/native.json"))
    controls=h["controls"](ns,source)+extra_controls(h,ns,source,zero)
    need(len(rows)==40 and sum(r["claims"] for r in rows)==366
         and sum(r["s06_handoff"]=="ACCEPTED" for r in rows)==39
         and len(controls)==28 and all(r["rejected"] for r in controls),"Candidate acceptance gate")
    return rows,controls

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,
         "Exact project Python and -B required")
    pin(ROOT/BASE_SCRIPT,BASE_SCRIPT_HASH);h=runpy.run_path(str(ROOT/BASE_SCRIPT))
    authority_bytes=pin(HOME/h["REPORT"],h["REPORT_HASH"]);authority=json.loads(authority_bytes)
    need(authority["status"]=="S04_R4_PERMANENT_INDEXED_SCORING_CERTIFICATION_PASSED" and authority["installed"]
         and authority["protected_inputs_preserved"] is True and not authority["errors"],"S04 installed authority")
    fixed={ROOT/k:v for k,v in authority["installed_fingerprints"].items()}
    need(fixed[ROOT/h["S05"]]==h["S05_HASH"],"Unexpected installed S05")
    fixed.update({ROOT/h["S06"]:h["S06_HASH"],ROOT/BASE_SCRIPT:BASE_SCRIPT_HASH,
                  HOME/h["REPORT"]:h["REPORT_HASH"],HOME/h["INSTALLED"]:h["INSTALLED_HASH"],
                  HOME/h["CANDIDATE"]:h["CANDIDATE_HASH"],HOME/BASE_ZIP:BASE_ZIP_HASH})
    def verify():
        for path,fp in fixed.items():pin(path,fp)
    verify();say("PASS | exact S04, S05, S06 and Windows baseline authority")
    data=candidate_bytes();ns=load_candidate(data,ROOT/h["S05"]);downstream=runpy.run_path(str(ROOT/h["S06"]))
    path=HOME/("S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(HOME/BASE_ZIP) as base,zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as archive:
        need(base.testzip() is None and base.read("source/"+h["S05"])==pin(ROOT/h["S05"],h["S05_HASH"])
             and base.read("source/"+h["S06"])==pin(ROOT/h["S06"],h["S06_HASH"])
             and base.read("authority/"+h["REPORT"])==authority_bytes,"Source evidence mismatch")
        rows,controls=qualify(h,ns,downstream,base,authority,archive)
        verify()
        report={"status":"S05_R1_EVIDENCE_INTEGRITY_CANDIDATE_PASSED",
                "baseline_sha256":BASE_ZIP_HASH,"original_sha256":h["S05_HASH"],"candidate_sha256":CANDIDATE_HASH,
                "runs":rows,"controls":controls,"upstream_exclusions":["insufficient/original_vocabulary.json","insufficient/no_vocabulary.json"],
                "s06_nonempty_intake_passed":39,"s06_zero_claim_intake_blocked":1,
                "fresh_semantic_probes_pending":True,"protected_inputs_preserved":True,
                "application_patches":0,"production_activation":"NO-GO"}
        archive.writestr("candidate.py",data);archive.writestr("candidate_report.json",enc(report))
    with zipfile.ZipFile(path) as archive:
        need(archive.testzip() is None and archive.read("candidate.py")==data
             and archive.read("candidate_report.json")==enc(report),"Evidence readback")
        for r in rows:need(sha(archive.read("outputs/"+r["case"]+"/"+r["mode"]+".json"))==r["output_sha256"],"Output readback")
    verify()
    say("STATUS: "+report["status"]);say("COMPLETED: 40/40 | CLAIM SPANS: 366/366 | CONTROLS: 28/28")
    say("S06: 39 ACCEPTED | 1 ZERO-CLAIM INTAKE BLOCKER | FRESH SEMANTIC PROBES PENDING")
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(path));say("EVIDENCE SHA256: "+sha(path.read_bytes()))
    return 0
if __name__=="__main__":sys.exit(main())
