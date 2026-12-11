from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).parent
W, H = 1440, 1000
FONT = '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'
BOLD = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'

def f(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)

def text(d, xy, value, size=14, fill='#17243a', bold=False):
    d.text(xy, value, font=f(size, bold), fill=fill)

def roundrect(d, xy, radius, fill, outline=None, width=1):
    d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

def sidebar(d, role='Администратор', active='Обзор'):
    d.rectangle((0,0,246,H), fill='#ffffff')
    d.line((245,0,245,H), fill='#e7ebf1', width=2)
    roundrect(d,(20,26,54,60),10,'#4169e1')
    text(d,(31,30),'D',18,'#ffffff',True)
    text(d,(65,30),'DeskFlow',22,bold=True)
    nav=['Обзор','Заявки','＋ Новая заявка','Уведомления','Администрирование']
    y=104
    for item in nav:
        if item==active: roundrect(d,(14,y,230,y+44),9,'#edf2ff')
        text(d,(28,y+13),item,14,'#4169e1' if item==active else '#66738a',True)
        y+=52
    d.line((20,900,225,900),fill='#e7ebf1',width=1)
    roundrect(d,(22,920,58,956),18,'#e8edff')
    text(d,(34,927),'А',15,'#4169e1',True)
    text(d,(68,920),'Александр Петров',12,bold=True)
    text(d,(68,940),role,11,'#758198')

def dashboard():
    im=Image.new('RGB',(W,H),'#f5f7fb'); d=ImageDraw.Draw(im); sidebar(d)
    text(d,(292,46),'РАБОЧЕЕ ПРОСТРАНСТВО',11,'#91a0b7',True)
    text(d,(292,70),'Добрый день, Александр!',30,bold=True)
    text(d,(292,115),'Здесь собрана актуальная информация по обращениям.',14,'#758198')
    roundrect(d,(1165,68,1390,116),9,'#4169e1'); text(d,(1190,84),'＋ Создать заявку',14,'#ffffff',True)
    stats=[('Всего заявок','128','В доступной вам области'),('В работе','34','Требуют внимания'),('Завершено','94','Решённые и закрытые')]
    for i,(label,num,sub) in enumerate(stats):
        x=292+i*365
        roundrect(d,(x,165,x+345,300),13,'#ffffff','#e7ebf1')
        text(d,(x+22,188),label,13,'#758198')
        text(d,(x+22,215),num,34,bold=True)
        text(d,(x+22,265),sub,11,'#758198')
    roundrect(d,(292,324,1390,935),13,'#ffffff','#e7ebf1')
    text(d,(318,350),'Последние заявки',18,bold=True)
    text(d,(318,378),'Недавно обновлённые обращения',12,'#758198')
    text(d,(1260,357),'Все заявки →',12,'#4169e1',True)
    headers=[('ЗАЯВКА',318),('КАТЕГОРИЯ',750),('ПРИОРИТЕТ',990),('СТАТУС',1120),('ДАТА',1280)]
    d.line((315,416,1365,416),fill='#e7ebf1',width=1)
    for label,x in headers: text(d,(x,430),label,10,'#99a3b4',True)
    rows=[('#128 · Не работает корпоративная почта','Мария Иванова','Программное обеспечение','Высокий','В работе','11.12.2026'),('#127 · Нет доступа к сетевой папке','Иван Смирнов','Доступы','Обычный','Назначена','11.12.2026'),('#126 · Принтер не печатает','Ольга Кузнецова','Оборудование','Обычный','Решена','10.12.2026'),('#125 · Не подключается Wi-Fi','Дмитрий Волков','Сеть','Высокий','Новая','10.12.2026')]
    y=475
    for title,author,cat,prio,status,date in rows:
        text(d,(318,y),title,12,bold=True); text(d,(318,y+23),author,10,'#758198')
        text(d,(750,y+9),cat,11,'#536078')
        color='#fff3df' if prio=='Высокий' else '#edf2ff'; fg='#a76a14' if prio=='Высокий' else '#4565cb'
        roundrect(d,(990,y+2,1085,y+29),14,color); text(d,(1002,y+8),prio,10,fg,True)
        status_color='#fff3df' if status=='В работе' else '#e6f6ef' if status=='Решена' else '#edf2ff'
        status_fg='#a76a14' if status=='В работе' else '#18805a' if status=='Решена' else '#4565cb'
        roundrect(d,(1120,y+2,1210,y+29),14,status_color); text(d,(1131,y+8),status,10,status_fg,True)
        text(d,(1280,y+8),date,10,'#536078')
        d.line((315,y+51,1365,y+51),fill='#f0f2f6',width=1)
        y+=105
    im.save(OUT/'dashboard_mockup.png')

def ticket():
    im=Image.new('RGB',(W,H),'#f5f7fb'); d=ImageDraw.Draw(im); sidebar(d,'Специалист','Заявки')
    text(d,(292,45),'ЗАЯВКА #128',11,'#91a0b7',True)
    text(d,(292,70),'Не работает корпоративная почта',28,bold=True)
    text(d,(292,115),'Создана 11.12.2026 в 09:42 · Мария Иванова',13,'#758198')
    roundrect(d,(1230,70,1390,116),9,'#f0f3f8'); text(d,(1250,85),'← К списку',13,'#46536b',True)
    roundrect(d,(292,160,1000,940),13,'#ffffff','#e7ebf1')
    roundrect(d,(320,190,405,219),14,'#fff3df'); text(d,(334,198),'В работе',10,'#a76a14',True)
    roundrect(d,(418,190,545,219),14,'#edf2ff'); text(d,(432,198),'Высокий приоритет',10,'#4565cb',True)
    text(d,(320,250),'Описание',17,bold=True)
    text(d,(320,286),'После обновления рабочего компьютера перестала открываться',13,'#536078')
    text(d,(320,311),'корпоративная почта. Веб-версия также выдаёт ошибку авторизации.',13,'#536078')
    text(d,(320,336),'Проблема мешает обработке входящих обращений.',13,'#536078')
    d.line((320,378,970,378),fill='#e7ebf1',width=1)
    text(d,(320,405),'Обсуждение',17,bold=True)
    text(d,(320,452),'Александр Петров',12,bold=True); text(d,(815,452),'11.12.2026 10:15',10,'#758198')
    text(d,(320,480),'Проверяю состояние учётной записи и доступность почтового сервера.',12,'#536078')
    d.line((320,510,970,510),fill='#e7ebf1',width=1)
    text(d,(320,535),'Мария Иванова',12,bold=True); text(d,(815,535),'11.12.2026 10:02',10,'#758198')
    text(d,(320,563),'Ошибка появляется и в браузере, и в приложении Outlook.',12,'#536078')
    roundrect(d,(320,620,970,735),8,'#ffffff','#dfe4ed'); text(d,(340,640),'Напишите комментарий...',12,'#9aa4b5')
    roundrect(d,(810,755,970,800),8,'#4169e1'); text(d,(850,770),'Отправить',12,'#ffffff',True)
    roundrect(d,(1020,160,1390,940),13,'#ffffff','#e7ebf1')
    text(d,(1045,188),'Параметры',17,bold=True)
    items=[('Автор','Мария Иванова'),('Исполнитель','Александр Петров'),('Категория','Программное обеспечение'),('Последнее изменение','11.12.2026 10:15')]
    y=235
    for lab,val in items:
        text(d,(1045,y),lab,10,'#758198'); text(d,(1045,y+21),val,12,bold=True); y+=74
    d.line((1045,540,1365,540),fill='#e7ebf1',width=1)
    text(d,(1045,565),'Изменить статус',11,'#758198'); roundrect(d,(1045,588,1365,632),8,'#ffffff','#dfe4ed'); text(d,(1060,602),'В работе  ▾',12)
    roundrect(d,(1045,646,1365,690),8,'#4169e1'); text(d,(1140,660),'Обновить статус',12,'#ffffff',True)
    d.line((1045,715,1365,715),fill='#e7ebf1',width=1)
    text(d,(1045,738),'История статусов',15,bold=True)
    hist=[('В работе','11.12.2026 10:15 · Александр Петров'),('Назначена','11.12.2026 09:55 · Администратор'),('Новая','11.12.2026 09:42 · Мария Иванова')]
    y=775
    for a,b in hist:
        text(d,(1045,y),a,11,bold=True); text(d,(1045,y+20),b,9,'#758198'); y+=50
    im.save(OUT/'ticket_mockup.png')

if __name__=='__main__':
    dashboard(); ticket()
