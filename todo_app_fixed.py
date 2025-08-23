import streamlit as st
import json
import os
import time
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Настройка страницы
st.set_page_config(
    page_title="Список дел",
    page_icon="✅",
    layout="wide"
)

# Инициализация состояния сессии - СРАЗУ В НАЧАЛЕ
if 'todos' not in st.session_state:
    st.session_state.todos = []

# Состояние для помодоро таймера
if 'pomodoro_active' not in st.session_state:
    st.session_state.pomodoro_active = False
if 'pomodoro_start_time' not in st.session_state:
    st.session_state.pomodoro_start_time = None
if 'pomodoro_duration' not in st.session_state:
    st.session_state.pomodoro_duration = 25 * 60  # 25 минут по умолчанию
if 'pomodoro_task_id' not in st.session_state:
    st.session_state.pomodoro_task_id = None
if 'pomodoro_break' not in st.session_state:
    st.session_state.pomodoro_break = False

# Новые состояния для расширенных функций
if 'categories' not in st.session_state:
    st.session_state.categories = ["Работа", "Личное", "Учеба", "Здоровье", "Хобби"]
if 'goals' not in st.session_state:
    st.session_state.goals = []
if 'achievements' not in st.session_state:
    st.session_state.achievements = []
if 'pomodoro_sessions' not in st.session_state:
    st.session_state.pomodoro_sessions = []
if 'task_time_tracking' not in st.session_state:
    st.session_state.task_time_tracking = {}

# Функция для сохранения задач в файл
def save_todos():
    with open('todos.json', 'w', encoding='utf-8') as f:
        json.dump(st.session_state.todos, f, ensure_ascii=False, indent=2)

# Функция для загрузки задач из файла
def load_todos():
    if os.path.exists('todos.json'):
        with open('todos.json', 'r', encoding='utf-8') as f:
            st.session_state.todos = json.load(f)

# Загружаем сохраненные задачи при запуске
if not st.session_state.todos:
    load_todos()

# Функция для управления помодоро таймером
def start_pomodoro(task_id, duration_minutes=25):
    st.session_state.pomodoro_active = True
    st.session_state.pomodoro_start_time = time.time()
    st.session_state.pomodoro_duration = duration_minutes * 60
    st.session_state.pomodoro_task_id = task_id
    st.session_state.pomodoro_break = False

def stop_pomodoro():
    if st.session_state.pomodoro_active and st.session_state.pomodoro_start_time:
        # Сохраняем сессию помодоро
        session_duration = time.time() - st.session_state.pomodoro_start_time
        session_data = {
            "task_id": st.session_state.pomodoro_task_id,
            "duration": session_duration,
            "completed": session_duration >= st.session_state.pomodoro_duration * 0.8,  # 80% времени
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        st.session_state.pomodoro_sessions.append(session_data)
        
        # Обновляем время, потраченное на задачу
        task_id = st.session_state.pomodoro_task_id
        if task_id not in st.session_state.task_time_tracking:
            st.session_state.task_time_tracking[task_id] = 0
        st.session_state.task_time_tracking[task_id] += session_duration
    
    st.session_state.pomodoro_active = False
    st.session_state.pomodoro_start_time = None
    st.session_state.pomodoro_task_id = None
    st.session_state.pomodoro_break = False

def get_pomodoro_progress():
    if not st.session_state.pomodoro_active or st.session_state.pomodoro_start_time is None:
        return 0, 0, 0, False
    
    elapsed = time.time() - st.session_state.pomodoro_start_time
    remaining = max(0, st.session_state.pomodoro_duration - elapsed)
    progress = min(1.0, elapsed / st.session_state.pomodoro_duration)
    
    # Проверяем, закончился ли таймер
    timer_finished = False
    if remaining <= 0:
        stop_pomodoro()  # Используем функцию stop_pomodoro для сохранения данных
        st.session_state.pomodoro_break = True
        timer_finished = True
    
    return progress, elapsed, remaining, timer_finished

# Функции для целей и достижений
def add_goal(title, target_count, deadline, category):
    new_goal = {
        "id": len(st.session_state.goals) + 1,
        "title": title,
        "target_count": target_count,
        "current_count": 0,
        "deadline": deadline,
        "category": category,
        "created_at": datetime.now().strftime("%Y-%m-%d"),
        "completed": False
    }
    st.session_state.goals.append(new_goal)

def check_achievements():
    # Проверяем достижения на основе статистики
    total_tasks = len(st.session_state.todos)
    completed_tasks = sum(1 for todo in st.session_state.todos if todo["completed"])
    total_pomodoro_sessions = len(st.session_state.pomodoro_sessions)
    
    achievements_to_check = [
        {"id": "first_task", "title": "Первая задача", "condition": total_tasks >= 1, "icon": "🎯"},
        {"id": "task_master", "title": "Мастер задач", "condition": total_tasks >= 10, "icon": "🏆"},
        {"id": "completionist", "title": "Завершитель", "condition": completed_tasks >= 5, "icon": "✅"},
        {"id": "pomodoro_starter", "title": "Помодоро новичок", "condition": total_pomodoro_sessions >= 1, "icon": "🍅"},
        {"id": "pomodoro_expert", "title": "Помодоро эксперт", "condition": total_pomodoro_sessions >= 10, "icon": "🔥"},
        {"id": "daily_streak", "title": "Ежедневная рутина", "condition": len(set(todo["created_at"][:10] for todo in st.session_state.todos)) >= 3, "icon": "📅"}
    ]
    
    for achievement in achievements_to_check:
        if achievement["condition"] and achievement["id"] not in [a["id"] for a in st.session_state.achievements]:
            st.session_state.achievements.append({
                "id": achievement["id"],
                "title": achievement["title"],
                "icon": achievement["icon"],
                "unlocked_at": datetime.now().strftime("%Y-%m-%d %H:%M")
            })

# Функции для аналитики
def create_productivity_chart():
    if not st.session_state.pomodoro_sessions:
        return None
    
    df = pd.DataFrame(st.session_state.pomodoro_sessions)
    df['date'] = pd.to_datetime(df['timestamp']).dt.date
    daily_stats = df.groupby('date').agg({
        'duration': 'sum',
        'completed': 'sum'
    }).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=daily_stats['date'],
        y=daily_stats['duration'] / 3600,  # Конвертируем в часы
        name='Время работы (часы)',
        marker_color='lightblue'
    ))
    fig.add_trace(go.Scatter(
        x=daily_stats['date'],
        y=daily_stats['completed'],
        name='Завершенные помодоро',
        mode='lines+markers',
        line=dict(color='green', width=3)
    ))
    
    fig.update_layout(
        title='Продуктивность по дням',
        xaxis_title='Дата',
        yaxis_title='Время/Количество',
        height=400
    )
    
    return fig

def create_category_chart():
    if not st.session_state.todos:
        return None
    
    category_counts = {}
    for todo in st.session_state.todos:
        category = todo.get('category', 'Без категории')
        if category not in category_counts:
            category_counts[category] = {'total': 0, 'completed': 0}
        category_counts[category]['total'] += 1
        if todo['completed']:
            category_counts[category]['completed'] += 1
    
    categories = list(category_counts.keys())
    completed = [category_counts[cat]['completed'] for cat in categories]
    pending = [category_counts[cat]['total'] - category_counts[cat]['completed'] for cat in categories]
    
    fig = go.Figure(data=[
        go.Bar(name='Завершено', x=categories, y=completed, marker_color='green'),
        go.Bar(name='В процессе', x=categories, y=pending, marker_color='orange')
    ])
    
    fig.update_layout(
        title='Задачи по категориям',
        barmode='stack',
        height=400
    )
    
    return fig

# Заголовок приложения
st.title("📝 Список дел")
st.markdown("---")

# Создаем три колонки
col1, col2, col3 = st.columns([1, 2, 1])

with col1:
    st.subheader("➕ Добавить задачу")
    
    # Форма для добавления новой задачи
    with st.form("add_todo_form"):
        new_task = st.text_input("Название задачи", placeholder="Введите задачу...")
        
        # Добавляем выбор категории
        category = st.selectbox("Категория", st.session_state.categories + ["Другое"])
        if category == "Другое":
            category = st.text_input("Введите название категории", placeholder="Новая категория...")
        
        priority = st.selectbox("Приоритет", ["Низкий", "Средний", "Высокий"])
        due_date = st.date_input("Срок выполнения")
        
        submitted = st.form_submit_button("Добавить задачу")
        
        if submitted and new_task.strip():
            new_todo = {
                "id": len(st.session_state.todos) + 1,
                "task": new_task.strip(),
                "category": category,
                "priority": priority,
                "due_date": due_date.strftime("%Y-%m-%d"),
                "completed": False,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            st.session_state.todos.append(new_todo)
            save_todos()
            st.success("Задача добавлена!")
            st.rerun()

with col2:
    st.subheader("📋 Ваши задачи")
    
    if not st.session_state.todos:
        st.info("У вас пока нет задач. Добавьте первую задачу!")
    else:
        # Фильтры
        filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
        
        with filter_col1:
            show_completed = st.checkbox("Показать выполненные", value=True)
        
        with filter_col2:
            priority_filter = st.selectbox("Фильтр по приоритету", ["Все", "Низкий", "Средний", "Высокий"])
        
        with filter_col3:
            category_filter = st.selectbox("Фильтр по категории", ["Все"] + list(set(todo.get('category', 'Без категории') for todo in st.session_state.todos)))
        
        with filter_col4:
            if st.button("🗑️ Очистить все"):
                st.session_state.todos = []
                save_todos()
                st.rerun()
        
        st.markdown("---")
        
        # Отображаем задачи
        for i, todo in enumerate(st.session_state.todos):
            # Применяем фильтры
            if not show_completed and todo["completed"]:
                continue
            if priority_filter != "Все" and todo["priority"] != priority_filter:
                continue
            if category_filter != "Все" and todo.get('category', 'Без категории') != category_filter:
                continue
            
            # Определяем цвет приоритета
            priority_colors = {
                "Низкий": "🟢",
                "Средний": "🟡", 
                "Высокий": "🔴"
            }
            
            # Создаем контейнер для каждой задачи
            with st.container():
                task_col1, task_col2, task_col3, task_col4, task_col5, task_col6 = st.columns([0.1, 0.4, 0.2, 0.1, 0.1, 0.1])
                
                with task_col1:
                    # Чекбокс для отметки выполнения
                    completed = st.checkbox("✓", value=todo["completed"], key=f"check_{todo['id']}", label_visibility="collapsed")
                    if completed != todo["completed"]:
                        todo["completed"] = completed
                        save_todos()
                        check_achievements()  # Проверяем достижения при выполнении задачи
                
                with task_col2:
                    # Название задачи
                    task_text = todo["task"]
                    if todo["completed"]:
                        task_text = f"~~{task_text}~~"
                    
                    st.markdown(f"**{task_text}**")
                    st.caption(f"Создано: {todo['created_at']} | Срок: {todo['due_date']}")
                    
                    # Показываем категорию
                    category = todo.get('category', 'Без категории')
                    st.caption(f"📁 {category}")
                
                with task_col3:
                    st.markdown(f"{priority_colors[todo['priority']]} {todo['priority']}")
                    
                    # Показываем время, потраченное на задачу
                    task_id = todo['id']
                    if task_id in st.session_state.task_time_tracking:
                        time_spent = st.session_state.task_time_tracking[task_id]
                        hours = int(time_spent // 3600)
                        minutes = int((time_spent % 3600) // 60)
                        st.caption(f"⏱️ {hours}ч {minutes}м")
                
                with task_col4:
                    # Кнопка помодоро
                    if not todo["completed"]:
                        if st.button("🍅", key=f"pomodoro_{todo['id']}", help="Запустить помодоро таймер"):
                            start_pomodoro(todo['id'])
                            st.rerun()
                
                with task_col5:
                    # Кнопка редактирования
                    if st.button("✏️", key=f"edit_{todo['id']}", help="Редактировать задачу"):
                        st.session_state.editing_task = todo['id']
                        st.rerun()
                
                with task_col6:
                    # Кнопка удаления
                    if st.button("🗑️", key=f"delete_{todo['id']}", help="Удалить задачу"):
                        st.session_state.todos.pop(i)
                        save_todos()
                        st.rerun()
                
                st.markdown("---")

# Третья колонка - Помодоро таймер
with col3:
    st.subheader("🍅 Помодоро таймер")
    
    # Отображение активного таймера
    if st.session_state.pomodoro_active:
        progress, elapsed, remaining, timer_finished = get_pomodoro_progress()
        
        # Показываем уведомление о завершении таймера
        if timer_finished:
            st.balloons()
            st.success("🎉 Помодоро завершен! Время для перерыва!")
        
        # Находим задачу для отображения
        current_task = None
        if st.session_state.pomodoro_task_id:
            for todo in st.session_state.todos:
                if todo['id'] == st.session_state.pomodoro_task_id:
                    current_task = todo
                    break
        
        if current_task:
            st.markdown(f"**Работаем над:** {current_task['task']}")
        
        # Создаем контейнеры для автоматического обновления
        time_container = st.empty()
        progress_container = st.empty()
        
        # Отображение времени с автоматическим обновлением
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)
        time_container.markdown(f"**Осталось:** {minutes:02d}:{seconds:02d}")
        
        # Прогресс-бар с автоматическим обновлением
        progress_container.progress(progress)
        
        # Автоматическое обновление каждую секунду
        if remaining > 0:
            time.sleep(1)
            st.rerun()
        
        # Кнопки управления
        if st.button("⏹️ Остановить", key="stop_pomodoro"):
            stop_pomodoro()
            st.rerun()
        
        # Настройки таймера
        st.markdown("---")
        st.markdown("**Настройки:**")
        
        pomodoro_duration = st.slider(
            "Длительность помодоро (мин)", 
            min_value=5, 
            max_value=60, 
            value=25,
            key="pomodoro_duration_slider"
        )
        
        if st.button("🔄 Перезапустить с новыми настройками"):
            if current_task:
                start_pomodoro(current_task['id'], pomodoro_duration)
                st.rerun()
    
    else:
        if st.session_state.pomodoro_break:
            st.success("🎉 Помодоро завершен!")
            st.markdown("**Рекомендуемый перерыв:** 5 минут")
            
            if st.button("✅ Завершить перерыв"):
                st.session_state.pomodoro_break = False
                st.rerun()
        else:
            st.info("Таймер не активен")
            st.markdown("Нажмите 🍅 рядом с задачей, чтобы запустить помодоро таймер")
        
        # Настройки по умолчанию
        st.markdown("---")
        st.markdown("**Настройки по умолчанию:**")
        
        default_duration = st.slider(
            "Длительность помодоро (мин)", 
            min_value=5, 
            max_value=60, 
            value=25,
            key="default_pomodoro_duration"
        )
        
        st.session_state.pomodoro_duration = default_duration * 60
        
        # Информация о технике помодоро
        st.markdown("---")
        st.markdown("**💡 О технике Помодоро:**")
        st.markdown("""
        - 🍅 25 минут работы
        - ☕ 5 минут перерыва
        - 🔄 После 4 помодоро - длинный перерыв 15-30 минут
        - 🎯 Фокусируйтесь на одной задаче
        """)

# Расширенная статистика и аналитика
if st.session_state.todos:
    st.markdown("---")
    st.subheader("📊 Расширенная аналитика")
    
    # Основная статистика
    total_tasks = len(st.session_state.todos)
    completed_tasks = sum(1 for todo in st.session_state.todos if todo["completed"])
    pending_tasks = total_tasks - completed_tasks
    
    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
    
    with stat_col1:
        st.metric("Всего задач", total_tasks)
    
    with stat_col2:
        st.metric("Выполнено", completed_tasks)
    
    with stat_col3:
        st.metric("Осталось", pending_tasks)
    
    with stat_col4:
        total_pomodoro_sessions = len(st.session_state.pomodoro_sessions)
        st.metric("Помодоро сессий", total_pomodoro_sessions)
    
    # Прогресс выполнения
    if total_tasks > 0:
        progress = completed_tasks / total_tasks
        st.progress(progress)
        st.caption(f"Прогресс выполнения: {progress:.1%}")
    
    # Графики
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        productivity_fig = create_productivity_chart()
        if productivity_fig:
            st.plotly_chart(productivity_fig, use_container_width=True)
        else:
            st.info("Нет данных для графика продуктивности")
    
    with chart_col2:
        category_fig = create_category_chart()
        if category_fig:
            st.plotly_chart(category_fig, use_container_width=True)
        else:
            st.info("Нет данных для графика категорий")

# Система целей и достижений
st.markdown("---")
st.subheader("🎯 Цели и достижения")

goal_col1, goal_col2 = st.columns(2)

with goal_col1:
    st.markdown("**➕ Добавить цель**")
    with st.form("add_goal_form"):
        goal_title = st.text_input("Название цели", placeholder="Например: Выполнить 10 задач")
        goal_target = st.number_input("Целевое количество", min_value=1, value=5)
        goal_deadline = st.date_input("Срок достижения")
        goal_category = st.selectbox("Категория цели", st.session_state.categories)
        
        if st.form_submit_button("Добавить цель"):
            if goal_title.strip():
                add_goal(goal_title.strip(), goal_target, goal_deadline.strftime("%Y-%m-%d"), goal_category)
                st.success("Цель добавлена!")
                st.rerun()

with goal_col2:
    st.markdown("**🏆 Ваши цели**")
    if not st.session_state.goals:
        st.info("У вас пока нет целей. Добавьте первую цель!")
    else:
        for goal in st.session_state.goals:
            progress = min(1.0, goal['current_count'] / goal['target_count'])
            st.markdown(f"**{goal['title']}**")
            st.progress(progress)
            st.caption(f"{goal['current_count']}/{goal['target_count']} - {progress:.1%}")
            st.caption(f"Срок: {goal['deadline']} | Категория: {goal['category']}")
            st.markdown("---")

# Достижения
st.markdown("**🏅 Достижения**")
if not st.session_state.achievements:
    st.info("Пока нет достижений. Продолжайте работать над задачами!")
else:
    achievement_cols = st.columns(3)
    for i, achievement in enumerate(st.session_state.achievements):
        with achievement_cols[i % 3]:
            st.markdown(f"{achievement['icon']} **{achievement['title']}**")
            st.caption(f"Получено: {achievement['unlocked_at']}")

# Футер
st.markdown("---")
st.caption("Создано с помощью Streamlit ❤️")
