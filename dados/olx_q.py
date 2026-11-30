import json,re
OLXQ=[(r'RAMPAGE','rampage rebel',['RAMPAGE']),(r'COMPASS LONG','compass longitude',['COMPASS','LONGITUDE']),(r'COMPASS SPORT','compass sport',['COMPASS','SPORT']),
(r'PULSE DRIVE','pulse drive',['PULSE','DRIVE']),(r'FUSION','fusion titanium',['FUSION']),(r'ONIX PLUS 10TAT LTZ','onix plus ltz',['ONIX','PLUS','LTZ']),
(r'ONIX PLUS 10TAT LT1|ONIX PLUS 1.0 TURBO','onix plus lt turbo automatico',['ONIX','PLUS']),(r'ONIX PLUS 10TMT LT1','onix plus lt turbo',['ONIX','PLUS']),(r'ONIX PLUS 10MT LT1','onix plus lt 1.0',['ONIX','PLUS']),
(r'TORO FREEDOM','toro freedom 1.8',['TORO','FREEDOM']),(r'ONIX 1.0MT LT$','onix lt 1.0',['ONIX','LT']),(r'ONIX 10MT JOYE','onix joy',['ONIX','JOY']),(r'ONIX 10MT LT2|ONIX 1.0 LT2','onix lt 1.0',['ONIX','LT']),
(r'ARGO TREKKING','argo trekking 1.3',['ARGO','TREKKING']),(r'ARGO DRIVE','argo drive 1.0',['ARGO','DRIVE']),(r'POLO MF|POLO MA','polo 1.0 mpi',['POLO']),(r'POLO CL AD','polo comfortline 200 tsi',['POLO','COMFORTLINE']),
(r'POLO TRACK','polo track',['POLO','TRACK']),(r'VIRTUS CL','virtus comfortline',['VIRTUS','COMFORTLINE']),(r'VIRTUS HL','virtus highline',['VIRTUS','HIGHLINE']),
(r'KWID ZEN','kwid zen',['KWID','ZEN']),(r'KWID INTENS','kwid intense',['KWID','INTENSE']),(r'KWID OUTSID','kwid outsider',['KWID','OUTSIDER']),(r'COROLLA XEI','corolla xei 2.0',['COROLLA','XEI']),
(r'SANDERO SEDITION','sandero s edition',['SANDERO']),(r'SANDERO EXPR','sandero expression 1.0',['SANDERO']),(r'SANDERO AUTH','sandero authentique 1.0',['SANDERO']),
(r'KA SE PLUS AT1.5','ka sedan 1.5 automatico',['KA','SEDAN']),(r'KA SE 1.5 SD','ka sedan 1.5',['KA','SEDAN']),(r'KA SE PLUS 1.0 SD|KA SE 1.0 SD|KA SE 1.0 SEDAN','ka sedan 1.0',['KA','SEDAN']),(r'KA SE','ka se 1.0',['KA','SE']),
(r'VELAR','range rover velar',['VELAR']),(r'XC40','volvo xc40 t5',['XC40']),(r'UNO ATTRACTIVE','uno attractive 1.0',['UNO','ATTRACTIVE']),(r'UNO DRIVE','uno drive 1.0',['UNO','DRIVE']),
(r'ETIOS SD XS','etios sedan xs automatico',['ETIOS']),(r'ETIOS SD X','etios sedan x automatico',['ETIOS']),(r'KICKS S MT','kicks s 1.6 manual',['KICKS']),(r'KICKS S DRCT','kicks s direct',['KICKS']),
(r'FOX CONNECT','fox connect',['FOX','CONNECT']),(r'FOX TL|FOX 1.0 TRENDLINE','fox trendline 1.0',['FOX']),(r'HB20 1.6A','hb20 1.6 comfort automatico',['HB20','1.6']),(r'HB20 1.6 COMFORT','hb20 1.6 comfort',['HB20','1.6']),
(r'HB20 10M COMFORT','hb20 comfort 1.0',['HB20','COMFORT']),(r'HB20 1.0M UNIQUE','hb20 unique',['HB20']),(r'HB20 10M VISION','hb20 vision 1.0',['HB20','VISION']),
(r'LOGAN ZEN','logan zen 1.0',['LOGAN']),(r'LOGAN LIFE','logan life 1.0',['LOGAN']),(r'QQ','chery qq',['QQ']),(r'COBALT','cobalt ltz 1.8 automatico',['COBALT']),(r'V-DRIVE','versa v-drive',['V-DRIVE']),
(r'MOBI LIKE','mobi like',['MOBI','LIKE']),(r'MOBI EASY','mobi easy',['MOBI','EASY']),(r'C4CACTUS FEEL PK','c4 cactus feel pack',['CACTUS']),(r'C4CACTUS FEEL AT','c4 cactus feel automatico',['CACTUS']),
(r'C4CACTUS XSE','c4 cactus x-series',['CACTUS']),(r'208 LIKE','peugeot 208 like',['208']),(r'SPIN 18L AT PREMIER','spin premier',['SPIN','PREMIER']),(r'SPIN 1.8 LS','spin ls 1.8',['SPIN']),
(r'PRISMA','prisma joy',['PRISMA']),(r'CRONOS DRIVE 1.0','cronos drive 1.0',['CRONOS']),(r'MARCH','nissan march s 1.0',['MARCH']),(r'GOL 1.0L MC4','gol 1.0',['GOL']),
(r'AMAROK','amarok se 4x4',['AMAROK']),(r'SAVEIRO','saveiro robust',['SAVEIRO']),(r'NIVUS','nivus comfortline',['NIVUS']),(r'TIGGO 8','tiggo 8',['TIGGO']),
(r'T-CROSS','t-cross sense',['T-CROSS']),(r'VERSA 1.0','versa 1.0',['VERSA'])]
def q_for(t):
    T=t.upper().replace('CHEV/','').replace('CHEVROLET/','')
    for rx,q,m in OLXQ:
        if re.search(rx,T): return q,m
fr=json.load(open('freitas.json',encoding='utf-8'));so=json.load(open('sodre.json',encoding='utf-8'))
items={}
for r in fr:
    q,m=q_for(r[2]);y=int(r[3].split('/')[1]);items[(q,y)]=m
for r in so:
    q,m=q_for(r['t']);y=int(r['y'].split('/')[1]);items[(q,y)]=m
L=[[q+' '+str(y),y,m] for (q,y),m in items.items()]
json.dump(L,open('olx_queries.json','w'),ensure_ascii=False);print(len(L));print(json.dumps(L,ensure_ascii=False))
