# Research Sources - Do an Fanpage Facebook NLP

## Muc dich

File nay la so nguon tham khao cho che do Q&A ve do an. Khi tra loi cac cau hoi sau nay, can uu tien dua ra lap luan dua tren cac nguon trong file nay va bo sung nguon moi neu cau hoi can thong tin cap nhat.

Quy uoc:

- `Primary` = tai lieu chinh thuc, paper goc, documentation cua cong cu.
- `Secondary` = bai tong quan, Wikipedia, blog, bai viet giai thich.
- `Need recheck` = can mo lai khi co mang/quyen truy cap tot hon.

## 1. Facebook Graph API va Meta Platform

### Primary

- Meta Graph API documentation: https://developers.facebook.com/docs/graph-api/
- Meta Pages API documentation: https://developers.facebook.com/docs/pages-api/
- Meta Platform Terms: https://developers.facebook.com/terms/

Ghi chu: cong cu web hien tai gap `429 Too Many Requests` khi mo truc tiep trang Meta Developers. Khi can tra loi chi tiet ve endpoint/quyen API, can mo lai nguon chinh thuc nay va trich dan cu the.

### Secondary

- Facebook Platform overview: https://en.wikipedia.org/wiki/Facebook_Platform

Dung de nam tong quan Graph API la thanh phan loi cua Facebook Platform, nhung khong thay the tai lieu chinh thuc khi viet bao cao.

## 2. Vietnamese NLP va Sentiment Analysis

### Primary / Paper

- PhoBERT: Pre-trained language models for Vietnamese: https://arxiv.org/abs/2003.00744

Ghi chu: paper gioi thieu PhoBERT-base va PhoBERT-large, cac mo hinh ngon ngu don ngu tieng Viet quy mo lon, phu hop de trich trong phan NLP tieng Viet.

### Primary / Documentation

- Hugging Face Transformers text classification: https://huggingface.co/docs/transformers/tasks/sequence_classification

Dung cho phan fine-tune hoac su dung transformer cho bai toan phan loai sentiment.

### Can bo sung sau

- UIT-VSFC dataset source.
- VLSP Vietnamese sentiment dataset source.
- ViSoBERT model card/paper/source chinh thuc.
- underthesea documentation.
- pyvi documentation.
- VnCoreNLP paper/documentation.

## 3. Topic Modeling

### Primary / Documentation

- BERTopic documentation: https://maartengr.github.io/BERTopic/

Ghi chu: BERTopic dung transformer embeddings va c-TF-IDF de tao topic de dien giai; tai lieu co quick start, API, visualization va citation.

### Primary / Paper

- BERTopic paper citation nam trong documentation: https://arxiv.org/abs/2203.05794

Can mo truc tiep paper khi viet phan co so ly thuyet topic modeling nang cao.

## 4. Machine Learning Baseline va Metrics

### Primary / Documentation

- scikit-learn IsolationForest: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html
- scikit-learn metrics API: https://scikit-learn.org/stable/modules/model_evaluation.html

Dung cho anomaly detection baseline va cac metric nhu accuracy, precision, recall, F1, MAE, RMSE, R2.

### Primary / Paper

- Scikit-learn: Machine Learning in Python: https://arxiv.org/abs/1201.0490

Dung de trich dan scikit-learn trong bao cao neu can nguon hoc thuat.

## 5. Engagement Prediction

### Primary / Documentation

- CatBoostRegressor documentation: https://catboost.ai/docs/en/concepts/python-reference_catboostregressor
- LightGBM Python API: https://lightgbm.readthedocs.io/en/stable/Python-API.html

Dung cho module du doan engagement neu chon CatBoost hoac LightGBM.

### Can bo sung sau

- XGBoost documentation.
- SHAP documentation/paper.
- Bai nghien cuu ve social media engagement prediction.

## 6. Dashboard va Visualization

### Primary / Documentation

- Streamlit `st.plotly_chart`: https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart
- Plotly Python documentation: https://plotly.com/python/

Dung cho dashboard Streamlit va bieu do Plotly.

## 7. Pipeline va Automation

### Primary / Documentation

- APScheduler user guide: https://apscheduler.readthedocs.io/en/stable/userguide.html

Dung cho scheduler chay daily pipeline va retrain pipeline.

## 8. Dao duc va phap ly du lieu mang xa hoi

### Primary

- Meta Platform Terms: https://developers.facebook.com/terms/
- Meta Privacy Policy: https://www.facebook.com/privacy/policy/

### Can bo sung sau

- Tai lieu ve social media data ethics.
- Tai lieu ve data anonymization.
- Quy dinh bao ve du lieu ca nhan tai Viet Nam neu can dua vao bao cao.

## 9. Nguyen tac tra loi Q&A sau nay

- Neu cau hoi lien quan API, luat, chinh sach, version thu vien hoac thong tin co the thay doi, phai kiem tra web truoc khi tra loi.
- Neu cau hoi lien quan kien thuc on dinh, co the tra loi tu context, nhung van nen dan nguon tu file nay neu la cau hoi hoc thuat/bao cao.
- Moi cau tra loi phuc vu bao cao nen co it nhat 1 den 3 nguon lien quan.
- Khi them nguon moi, cap nhat lai file nay de lan sau tra loi nhat quan.
