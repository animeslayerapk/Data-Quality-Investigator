import io
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
from sklearn.ensemble import IsolationForest

st.set_page_config(page_title="Data Quality Investigator", page_icon="🔎", layout="wide")
st.title("🔎 Data Quality Investigator")
st.caption("Investigate data issues, validate business rules, and review proposed repairs before exporting.")

@st.cache_data
def load_data(raw: bytes, name: str):
    if name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(raw))
    return pd.read_csv(io.BytesIO(raw))

def demo_data():
    return pd.DataFrame({
        "order_id":[1001,1002,1003,1003,1005,1006,1007,1008],
        "order_date":["2026-01-02","2026-01-04","2026-01-05","2026-01-05","2026-01-08","2026-01-09","2026-01-10","2026-01-11"],
        "delivery_date":["2026-01-04","2026-01-06","2026-01-04","2026-01-04","2026-01-10","2026-01-12","2026-01-13","2026-01-12"],
        "quantity":[2,1,3,3,-1,2,1,4], "unit_price":[12.5,8.0,4.0,4.0,10.0,np.nan,7.5,3.0],
        "line_total":[25,8,12,12,-10,18,7.5,12], "region":["North","South","North","North","East","West",None,"South"]})

st.sidebar.header("Dataset")
upload=st.sidebar.file_uploader("Upload CSV or Excel", type=["csv","xlsx","xls"])
if upload:
    try:
        df=load_data(upload.getvalue(), upload.name)
    except Exception as exc:
        st.error("We couldn't read this file. Please check that it is a valid, non-empty CSV or Excel file and try again.")
        with st.expander("Technical details"):
            st.code(f"{type(exc).__name__}: {exc}")
        st.stop()
else:
    df=demo_data()
    st.sidebar.info("Demo orders loaded. Upload your own file to investigate it.")

if df.empty:
    st.warning("The dataset is empty."); st.stop()

num_cols=list(df.select_dtypes(include=np.number).columns)
with st.expander("Dataset preview", expanded=True): st.dataframe(df, use_container_width=True)

a,b,c,d=st.columns(4)
a.metric("Rows", f"{len(df):,}"); b.metric("Columns", len(df.columns))
c.metric("Missing cells", int(df.isna().sum().sum())); d.metric("Exact duplicate rows", int(df.duplicated().sum()))

t1,t2,t3,t4,t5=st.tabs(["Profile & issues","Business rules","AI anomaly scan","Repair review","Export & audit"])
with t1:
    profile=pd.DataFrame({"column":df.columns,"dtype":[str(x) for x in df.dtypes],"missing":df.isna().sum().values,"missing_%":(df.isna().mean()*100).round(1).values,"distinct":df.nunique(dropna=True).values})
    st.subheader("Column profile"); st.dataframe(profile, use_container_width=True)
    if num_cols:
        chosen=st.selectbox("Numeric column distribution", num_cols)
        st.plotly_chart(px.histogram(df, x=chosen, marginal="box", title=f"Distribution: {chosen}"), use_container_width=True)
    issues=[]
    for col in df.columns:
        n=int(df[col].isna().sum())
        if n: issues.append({"issue":"Missing values","column":col,"count":n,"severity":"Medium"})
    dup=int(df.duplicated().sum())
    if dup: issues.append({"issue":"Exact duplicate rows","column":"(whole row)","count":dup,"severity":"Medium"})
    for col in num_cols:
        n=int((df[col]<0).sum())
        if n: issues.append({"issue":"Negative numeric values (review)","column":col,"count":n,"severity":"High"})
    st.subheader("Detected issues (signals, not automatic proof of errors)")
    st.dataframe(pd.DataFrame(issues) if issues else pd.DataFrame([{"issue":"No basic issues detected","column":"—","count":0,"severity":"Info"}]), use_container_width=True)
with t2:
    st.subheader("Configure checks")
    all_cols=list(df.columns)

    def suggested_index(options, preferred_names):
        """Choose a sensible default by column name; users can always override it."""
        normalized = {str(col).strip().lower().replace(" ", "_"): i + 1 for i, col in enumerate(options)}
        for preferred in preferred_names:
            if preferred in normalized:
                return normalized[preferred]
        for i, col in enumerate(options, start=1):
            name = str(col).strip().lower().replace(" ", "_")
            if any(token in name for token in preferred_names):
                return i
        return 0

    id_col=st.selectbox("Identifier column (optional)",["(skip)"]+all_cols,
                        index=suggested_index(all_cols,["order_id","customer_id","identifier","record_id","id","uuid"]))
    qty_col=st.selectbox("Quantity column (optional)",["(skip)"]+num_cols,
                         index=suggested_index(num_cols,["quantity","qty","units"]))
    price_col=st.selectbox("Unit price column (optional)",["(skip)"]+num_cols,
                           index=suggested_index(num_cols,["unit_price","price","unit_cost","cost"]))
    total_col=st.selectbox("Line total column (optional)",["(skip)"]+num_cols,
                           index=suggested_index(num_cols,["line_total","total","amount","revenue"]))
    date_col=st.selectbox("Order date column (optional)",["(skip)"]+all_cols,
                          index=suggested_index(all_cols,["order_date","purchase_date","created_at","date"]))
    delivery_col=st.selectbox("Delivery date column (optional)",["(skip)"]+all_cols,
                              index=suggested_index(all_cols,["delivery_date","delivered_at","ship_date","shipping_date"]))
    tolerance=st.number_input("Total mismatch tolerance", min_value=0.0, value=0.05, step=0.01)
    checks=[]
    if id_col!="(skip)":
        mask=df[id_col].duplicated(keep=False)&df[id_col].notna(); checks += [{"row_index":int(i),"rule":f"Duplicate identifier: {id_col}","observed":str(df.loc[i,id_col]),"severity":"High"} for i in df.index[mask]]
    if qty_col!="(skip)":
        mask=df[qty_col]<0; checks += [{"row_index":int(i),"rule":f"Negative quantity: {qty_col}","observed":str(df.loc[i,qty_col]),"severity":"High"} for i in df.index[mask.fillna(False)]]
    if price_col!="(skip)":
        mask=df[price_col]<0; checks += [{"row_index":int(i),"rule":f"Negative price: {price_col}","observed":str(df.loc[i,price_col]),"severity":"High"} for i in df.index[mask.fillna(False)]]
    if qty_col!="(skip)" and price_col!="(skip)" and total_col!="(skip)":
        expected=df[qty_col]*df[price_col]; mask=(df[total_col]-expected).abs()>tolerance
        checks += [{"row_index":int(i),"rule":"Line total does not match quantity × unit price","observed":f"total={df.loc[i,total_col]}, expected={expected.loc[i]}","severity":"Medium"} for i in df.index[mask.fillna(False)]]
    if date_col!="(skip)" and delivery_col!="(skip)":
        od=pd.to_datetime(df[date_col],errors="coerce"); dd=pd.to_datetime(df[delivery_col],errors="coerce"); mask=dd<od
        checks += [{"row_index":int(i),"rule":"Delivery date precedes order date","observed":f"{od.loc[i]} → {dd.loc[i]}","severity":"High"} for i in df.index[mask.fillna(False)]]
    st.metric("Rule violations",len(checks)); st.dataframe(pd.DataFrame(checks) if checks else pd.DataFrame(columns=["row_index","rule","observed","severity"]),use_container_width=True)
    if checks: st.download_button("Download rule violations CSV",pd.DataFrame(checks).to_csv(index=False),"rule_violations.csv","text/csv")
with t3:
    st.subheader("ML-based anomaly screening")
    st.caption("Isolation Forest flags unusual numeric rows for human review; flags are not proof of errors.")
    if len(num_cols) < 1 or len(df) < 5:
        st.info("At least one numeric column and five rows are needed for anomaly screening.")
    else:
        selected_num=st.multiselect("Numeric columns for model",num_cols,default=num_cols[:min(5,len(num_cols))])
        contamination=st.slider("Expected unusual-row fraction (%)",1,20,5)/100
        if selected_num:
            matrix=df[selected_num].replace([np.inf,-np.inf],np.nan)
            matrix=matrix.fillna(matrix.median()).fillna(0)
            if matrix.nunique().sum()==0:
                st.info("Selected columns have no variation; choose other columns.")
            else:
                model=IsolationForest(contamination=contamination,random_state=42,n_estimators=150)
                labels=model.fit_predict(matrix)
                scores=model.decision_function(matrix)
                anomaly_df=df.copy()
                anomaly_df["anomaly_flag"]=np.where(labels==-1,"Review","Typical")
                anomaly_df["anomaly_score"] = scores.round(5)
                st.metric("Rows flagged for review",int((labels==-1).sum()))
                st.dataframe(anomaly_df[anomaly_df["anomaly_flag"]=="Review"],use_container_width=True)
                st.download_button("Download anomaly screening CSV",anomaly_df.to_csv(index=False).encode(),"anomaly_screening.csv","text/csv")
with t4:
    st.subheader("Review proposed repairs")
    st.caption("Original data stays unchanged until you export the reviewed result.")
    missing_action=st.selectbox("Missing numeric values",["Leave unchanged","Fill with median","Fill with mean","Fill with zero"] )
    trim_text=st.checkbox("Trim leading/trailing spaces in text columns")
    remove_dupes=st.checkbox("Remove exact duplicate rows")
    out=df.copy(); changes=[]
    if trim_text:
        for col in out.select_dtypes(include=["object","string"]).columns:
            before=out[col].astype("string"); after=before.str.strip(); n=int((before.fillna("∅")!=after.fillna("∅")).sum()); out[col]=after
            if n: changes.append({"action":"Trim text","column":col,"affected_rows":n})
    if missing_action!="Leave unchanged":
        for col in out.select_dtypes(include=np.number).columns:
            n=int(out[col].isna().sum())
            if n:
                val={"Fill with median":out[col].median(),"Fill with mean":out[col].mean(),"Fill with zero":0}[missing_action]
                out[col]=out[col].fillna(val); changes.append({"action":missing_action,"column":col,"affected_rows":n,"fill_value":val})
    if remove_dupes:
        n=int(out.duplicated().sum()); out=out.drop_duplicates().reset_index(drop=True)
        if n: changes.append({"action":"Remove exact duplicates","column":"(whole row)","affected_rows":n})
    st.write("Proposed changes"); st.dataframe(pd.DataFrame(changes) if changes else pd.DataFrame([{"action":"No changes proposed"}]),use_container_width=True)
    l,r=st.columns(2); l.metric("Original rows",len(df)); r.metric("Preview rows",len(out)); st.dataframe(out.head(100),use_container_width=True)
with t5:
    st.subheader("Export reviewed dataset and audit log")
    st.download_button("Download repaired dataset CSV",out.to_csv(index=False).encode(),"reviewed_dataset.csv","text/csv")
    audit=pd.DataFrame(changes) if changes else pd.DataFrame([{"action":"No changes applied","note":"Export preview only; original dataset was not modified."}])
    st.download_button("Download repair audit CSV",audit.to_csv(index=False).encode(),"repair_audit.csv","text/csv")
    st.info("This prototype flags rule violations for human review. It does not certify data quality or infer a definitive root cause.")
