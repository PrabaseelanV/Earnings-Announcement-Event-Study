"""Portfolio reimplementation of Group 07's market-model event study.

The archived workbook remains an optional private input. Without it, run the
public audit using derived event-level CAR and average-return outputs.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp, t

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_WINDOWS = {"main": (-1, 1), "wide": (-5, 5), "post": (2, 5)}
COMMON_WINDOWS = {"main": (-1, 1), "wide_common": (-5, 4), "post_common": (2, 4)}
REFERENCE = {"main": (-0.014045, -1.053, .304),
             "wide": (-0.012208, -.703, .490),
             "post": (-.005457, -.985, .336)}

def market_model(stock, market):
    """OLS with intercept; returns alpha, beta, R-squared."""
    y = np.asarray(stock, dtype=float)
    x = np.asarray(market, dtype=float)
    X = np.column_stack((np.ones(len(x)), x))
    if len(y) != 40 or not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("Expected 40 finite paired estimation returns")
    if np.linalg.matrix_rank(X) != 2:
        raise ValueError("Market model design lacks rank")
    a, b = np.linalg.lstsq(X, y, rcond=None)[0]
    residual = y - (a + b * x)
    tss = ((y-y.mean())**2).sum()
    return a, b, 1 - (residual**2).sum()/tss if tss > 0 else np.nan

def exact_window(frame, lo, hi, key="tau"):
    sub = frame.loc[frame[key].between(lo, hi)].sort_values(key)
    if list(sub[key]) != list(range(lo, hi+1)):
        raise ValueError(f"Incomplete or duplicate window {lo}:{hi}")
    if not np.isfinite(sub[["stock_return", "market_return"]].to_numpy()).all():
        raise ValueError(f"Non-finite return in window {lo}:{hi}")
    return sub.copy()

def fit_event(frame, shift):
    frame = frame.copy()
    frame["tau"] = frame["archived_tau"] - shift
    est = exact_window(frame, -50, -11)
    a,b,r2 = market_model(est.stock_return, est.market_return)
    frame["ar"] = frame.stock_return - (a + b * frame.market_return)
    return frame, (a,b,r2)

def test_car(values):
    s = np.asarray(values, dtype=float)
    if len(s) < 2 or not np.isfinite(s).all():
        raise ValueError("Need at least two finite CAR observations")
    n=len(s); mu=float(s.mean()); sd=float(s.std(ddof=1))
    if sd <= 0: raise ValueError("Zero cross-sectional CAR variance")
    se=sd/np.sqrt(n); crit=float(t.ppf(.975,n-1))
    stat,p=ttest_1samp(s,0)
    return dict(n=n,mean_car=mu,t_stat=float(stat),p_value=float(p),ci_low=mu-crit*se,ci_high=mu+crit*se,
                decision="Reject H0" if p<.05 else "Fail to reject H0")

def holm(p):
    p=np.asarray(p,dtype=float); order=np.argsort(p); adj=np.empty(len(p))
    adj[order]=np.minimum(1.,np.maximum.accumulate((len(p)-np.arange(len(p)))*p[order]))
    return adj

def run_workbook(path):
    """Read the archived Excel inputs using saved numerical cell values.

    Never publishes underlying stock or index prices/returns. The date rule is
    applied to the recorded workbook timestamps and observed next trading row,
    which are not independently verified timestamps.
    """
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    meta={}
    for row in list(wb["Events"].values)[2:]:
        _,_,ticker,stamp,eid=row[:5]
        if eid is None: continue
        match=re.fullmatch(r"(.+) at (\d{1,2}) (AM|PM) (?:EST|EDT)", stamp)
        if not match: raise ValueError(f"Cannot parse timestamp {stamp}")
        day=pd.to_datetime(match[1]); hour=int(match[2])%12 + (12 if match[3]=="PM" else 0)
        previous=meta.setdefault(int(eid),{"tickers":[],"date":day,"hour":hour})
        if (day,hour)!=(previous["date"],previous["hour"]):raise ValueError("Inconsistent group timestamps")
        previous["tickers"].append(ticker)
    outs=[]; daily=[]; audits=[]
    for i, m in sorted(meta.items()):
        label=",".join(m["tickers"])
        ws=wb[label]
        frame=pd.DataFrame([r[:6] for r in list(ws.values)[2:]],columns=["date","price","market_price","stock_return","market_return","archived_tau"]).dropna(subset=["date"])
        frame["date"]=pd.to_datetime(frame.date)
        frame=frame.sort_values("date").reset_index(drop=True)
        for col in ("price","market_price","stock_return","market_return","archived_tau"):
            frame[col]=pd.to_numeric(frame[col],errors="coerce")
        z=frame.dropna(subset=["archived_tau"])
        if z.archived_tau.duplicated().any() or not z.date.is_unique or not (z.archived_tau%1==0).all():
            raise ValueError(f"Duplicate/noninteger date index: {label}")
        stored=frame.loc[frame.archived_tau==0,"date"].item()
        correct=frame.loc[frame.date>m["date"],"date"].min() if m["hour"]>=16 else m["date"]
        shift=int(frame.loc[frame.date==correct,"archived_tau"].item())
        if shift not in (0,1):raise ValueError(f"Unexpected alignment shift: {label}")
        # Check log returns for individual firms; grouped return series differs
        # from log changes of the average quoted price, as expected for average returns.
        diffs=[]
        for ret,price in [("stock_return","price"),("market_return","market_price")]:
            d=(frame[ret]-np.log(frame[price]/frame[price].shift())).dropna().abs().max();diffs.append(float(d))
        if diffs[1]>1e-8 or (len(m["tickers"])==1 and diffs[0]>1e-8):
            raise ValueError(f"Archived log returns not consistent with prices: {label}")
        audits.append(dict(event_id=i,tickers=label,announcement_date=m["date"].date(), recorded_release_hour_et=m["hour"],
                           archived_day0=stored.date(),aligned_day0=correct.date(),shift_trading_days=shift,
                           max_stock_log_change_difference=diffs[0],max_market_log_change_difference=diffs[1]))
        row=dict(event_id=i,tickers=label,announcement_date=m["date"].date(), archived_day0=stored.date(),aligned_day0=correct.date(),shift_trading_days=shift)
        for method,delta,windows in [("original",0,{**ORIGINAL_WINDOWS,**COMMON_WINDOWS}),("aligned",shift,COMMON_WINDOWS)]:
            fitted,params=fit_event(frame,delta)
            for k,v in zip(("alpha","beta","r_squared"),params):row[method+"_"+k]=v
            for name,(lo,hi) in windows.items():
                sec=exact_window(fitted,lo,hi)
                row[method+"_"+name]=float(sec.ar.sum())
            if method=="original":
                detail=exact_window(fitted,-1,1)
                for tau,name in [(-1,"ar_minus1"),(0,"ar_0"),(1,"ar_plus1")]:
                    row[name]=float(detail.loc[detail.tau==tau,"ar"].item())
            lo,hi=(-5,5) if method=="original" else (-5,4)
            for _,zrow in exact_window(fitted,lo,hi).iterrows():
                daily.append(dict(event_id=i,method=method,tau=int(zrow.tau),ar=zrow.ar))
        outs.append(row)
    wb.close()
    if len(outs)!=22 or sum(len(v["tickers"]) for v in meta.values())!=24:raise ValueError("Expected 22 groups / 24 firms")
    events=pd.DataFrame(outs); daily=pd.DataFrame(daily)
    aar=daily.groupby(["method","tau"],as_index=False).ar.mean().rename(columns={"ar":"aar"})
    aar["caar"]=aar.groupby("method").aar.cumsum()
    return events,aar,pd.DataFrame(audits)

def summarize(events):
    rows=[]
    for method,windows in [("original",ORIGINAL_WINDOWS),("original_common",COMMON_WINDOWS),("aligned",COMMON_WINDOWS),("aligned_date_grouped",COMMON_WINDOWS)]:
        for name,(lo,hi) in windows.items():
            key=("original" if method.startswith("original") else "aligned")+"_"+name
            values=events.groupby("aligned_day0")[key].mean() if method=="aligned_date_grouped" else events[key]
            rows.append(dict(method=method,window=f"[{lo:+d},{hi:+d}]",window_name=name,**test_car(values)))
    out=pd.DataFrame(rows)
    out["holm_p_within_grouped_family"]=np.nan
    mask=out.method=="aligned_date_grouped"
    out.loc[mask,"holm_p_within_grouped_family"]=holm(out.loc[mask,"p_value"])
    return out

def verify_reference(summary):
    for k,(mu,stat,p) in REFERENCE.items():
        row=summary[(summary.method=="original")&(summary.window_name==k)].iloc[0]
        if not (round(row.mean_car,6)==mu and round(row.t_stat,3)==stat and round(row.p_value,3)==p and row["n"]==22):
            raise AssertionError(f"Report replication mismatch: {k}")
    print("All three archived mean CARs, t-statistics and p-values match the report at published precision.")

def verify_report_tables(events, reference_path=ROOT/"data/report_reference.csv"):
    ref=pd.read_csv(reference_path).set_index("event_id")
    actual=events.set_index("event_id")
    if list(ref.index)!=list(actual.index) or not ref.tickers.equals(actual.tickers):
        raise AssertionError("Report event labels mismatch")
    for src,dst,places in [("original_alpha","alpha",6),("original_beta","beta",6),
                           ("original_r_squared","r_squared",3),("ar_minus1","ar_minus1",6),
                           ("ar_0","ar_0",6),("ar_plus1","ar_plus1",6),("original_main","car_main",6)]:
        if not np.allclose(actual[src].round(places),ref[dst],rtol=0,atol=1e-10):
            raise AssertionError(f"Published table mismatch: {dst}")
    print("All 154 published event-level entries (22 events × 7 values) match Tables B1 and C1 at report precision.")

def figures(summary,aar,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size":10.5,"axes.spines.top":False,"axes.spines.right":False,"axes.titleweight":"bold"})
    out.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(8.4,4.5))
    for method,label,color in [("original","Archived day-0 labels","#75889a"),("aligned","Timing-aligned day 0","#046c84")]:
        q=aar.query("method == @method and -5 <= tau <= 4").sort_values("tau")
        ax.plot(q.tau,100*q.caar,marker="o",ms=4,label=label,color=color,lw=2)
    ax.axhline(0,lw=1,color="#999");ax.axvspan(-1,1,color="#a6c9dc",alpha=.23);ax.axvline(0,ls="--",lw=1,color="#607080")
    ax.set(title="Cumulative average abnormal returns: timing sensitivity",xlabel="Trading days relative to event day 0",ylabel="Cumulative average abnormal log return (%)",xticks=range(-5,5))
    ax.legend(frameon=False,loc="lower left");ax.grid(axis="y",alpha=.18);fig.tight_layout();fig.savefig(out/"caar_timing_sensitivity.png",dpi=170);plt.close(fig)
    d=summary[(summary.method.isin(["original","aligned","aligned_date_grouped"])) & (summary.window_name=="main")].copy()
    labels=["Original (22 events)","Timing-aligned (22 events)","Aligned, date-grouped (20 dates)"]
    y=np.arange(3)
    fig,ax=plt.subplots(figsize=(8.4,3.4))
    ax.errorbar(100*d.mean_car,y,xerr=[100*(d.mean_car-d.ci_low),100*(d.ci_high-d.mean_car)],fmt="o",markersize=7,color="#046c84",ecolor="#70889a",capsize=4)
    ax.axvline(0,lw=1,color="#777",ls="--")
    ax.set(yticks=y,yticklabels=labels,title="Main-window 95% intervals include zero",
           xlabel="Mean CAR, log-return percentage points (nominal t interval)")
    ax.invert_yaxis();ax.grid(axis="x",alpha=.2);fig.tight_layout();fig.savefig(out/"main_window_confidence_intervals.png",dpi=170);plt.close(fig)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",type=Path,help="Optional original private workbook")
    ap.add_argument("--output",type=Path,default=ROOT/"reproduced")
    ap.add_argument("--write-derived",action="store_true",help="Write derived CAR/AAR files and audit to output")
    args=ap.parse_args(); args.output.mkdir(parents=True,exist_ok=True)
    if args.workbook:
        events,aar,audit=run_workbook(args.workbook)
        if args.write_derived:
            events.to_csv(args.output/"event_level_car.csv",index=False,float_format="%.14g")
            aar.to_csv(args.output/"daily_aar_caar.csv",index=False,float_format="%.14g")
            audit.to_csv(args.output/"timing_audit.csv",index=False,float_format="%.14g")
    else:
        events=pd.read_csv(ROOT/"data/event_level_car.csv")
        aar=pd.read_csv(ROOT/"data/daily_aar_caar.csv")
    summary=summarize(events);verify_reference(summary);verify_report_tables(events)
    summary.to_csv(args.output/"window_tests.csv",index=False,float_format="%.12g")
    figures(summary,aar,args.output/"figures")
    print(summary[["method","window","n","mean_car","p_value","holm_p_within_grouped_family"]].to_string(index=False))

if __name__=="__main__":main()
