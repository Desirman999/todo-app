import streamlit as st
import json
import os
import time
from datetime import datetime, timedelta

# Настройка страницы
st.set_page_config(
    page_title="Список дел",
    page_icon="✅",
    layout="wide"
)

# Инициализация состояния сессии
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

# Автоматическое обновление для таймера (убираем, так как это вызывает проблемы)
# if st.session_state.pomodoro_active:
#     time.sleep(1)
#     st.rerun()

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
        st.session_state.pomodoro_active = False
        st.session_state.pomodoro_break = True
        timer_finished = True
    
    return progress, elapsed, remaining, timer_finished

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
        priority = st.selectbox("Приоритет", ["Низкий", "Средний", "Высокий"])
        due_date = st.date_input("Срок выполнения")
        
        submitted = st.form_submit_button("Добавить задачу")
        
        if submitted and new_task.strip():
            new_todo = {
                "id": len(st.session_state.todos) + 1,
                "task": new_task.strip(),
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
        filter_col1, filter_col2, filter_col3 = st.columns(3)
        
        with filter_col1:
            show_completed = st.checkbox("Показать выполненные", value=True)
        
        with filter_col2:
            priority_filter = st.selectbox("Фильтр по приоритету", ["Все", "Низкий", "Средний", "Высокий"])
        
        with filter_col3:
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
            
            # Определяем цвет приоритета
            priority_colors = {
                "Низкий": "🟢",
                "Средний": "🟡", 
                "Высокий": "🔴"
            }
            
            # Создаем контейнер для каждой задачи
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([0.1, 0.5, 0.2, 0.1, 0.1])
                
                with col1:
                    # Чекбокс для отметки выполнения
                    if st.checkbox("✓", value=todo["completed"], key=f"check_{todo['id']}", label_visibility="collapsed"):
                        if not todo["completed"]:
                            todo["completed"] = True
                            save_todos()
                    else:
                        if todo["completed"]:
                            todo["completed"] = False
                            save_todos()
                
                with col2:
                    # Название задачи
                    task_text = todo["task"]
                    if todo["completed"]:
                        task_text = f"~~{task_text}~~"
                    
                    st.markdown(f"**{task_text}**")
                    st.caption(f"Создано: {todo['created_at']} | Срок: {todo['due_date']}")
                
                with col3:
                    st.markdown(f"{priority_colors[todo['priority']]} {todo['priority']}")
                
                with col4:
                    # Кнопка помодоро
                    if not todo["completed"]:
                        if st.button("🍅", key=f"pomodoro_{todo['id']}", help="Запустить помодоро таймер"):
                            start_pomodoro(todo['id'])
                            st.rerun()
                
                with col5:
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
        
        # Отображение времени
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)
        st.markdown(f"**Осталось:** {minutes:02d}:{seconds:02d}")
        
        # Прогресс-бар
        st.progress(progress)
        
        # Кнопки управления
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        
        with col_btn1:
            if st.button("🔄 Обновить", key="refresh_pomodoro"):
                st.rerun()
        
        with col_btn2:
            if st.button("⏸️ Пауза", key="pause_pomodoro"):
                # Простая пауза - можно расширить
                st.info("Пауза (функция в разработке)")
        
        with col_btn3:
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

# Статистика
if st.session_state.todos:
    st.markdown("---")
    st.subheader("📊 Статистика")
    
    total_tasks = len(st.session_state.todos)
    completed_tasks = sum(1 for todo in st.session_state.todos if todo["completed"])
    pending_tasks = total_tasks - completed_tasks
    
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    
    with stat_col1:
        st.metric("Всего задач", total_tasks)
    
    with stat_col2:
        st.metric("Выполнено", completed_tasks)
    
    with stat_col3:
        st.metric("Осталось", pending_tasks)
    
    # Прогресс выполнения
    if total_tasks > 0:
        progress = completed_tasks / total_tasks
        st.progress(progress)
        st.caption(f"Прогресс выполнения: {progress:.1%}")

# Футер
st.markdown("---")
st.caption("Создано с помощью Streamlit ❤️")
