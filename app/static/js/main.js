// Основной JavaScript файл для проекта

document.addEventListener('DOMContentLoaded', function() {
    console.log('Legal Analysis Service loaded');
    
    // Обработка форм
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', handleFormSubmit);
    });
    
    // Анимация прогресс-бара
    animateProgressBars();
    
    // Добавление интерактивности к карточкам
    addCardInteractivity();
});

function handleFormSubmit(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    
    // Простая валидация
    const contact = formData.get('contact') || form.querySelector('#contact')?.value;
    const consent = formData.get('consent') || form.querySelector('#consent')?.checked;
    
    if (!contact) {
        showAlert('Пожалуйста, укажите контактную информацию', 'warning');
        return;
    }
    
    if (!consent) {
        showAlert('Необходимо согласие на обработку данных', 'warning');
        return;
    }
    
    // Имитация отправки данных
    showAlert('Спасибо! Мы свяжемся с вами в течение дня', 'success');
    form.reset();
}

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    container.insertBefore(alertDiv, container.firstChild);
    
    // Автоматическое скрытие через 5 секунд
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

function animateProgressBars() {
    const progressBars = document.querySelectorAll('.progress-bar');
    progressBars.forEach(bar => {
        const width = bar.style.width;
        bar.style.width = '0%';
        
        setTimeout(() => {
            bar.style.transition = 'width 1s ease-in-out';
            bar.style.width = width;
        }, 500);
    });
}

function addCardInteractivity() {
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.boxShadow = '0 0.5rem 1rem rgba(0, 0, 0, 0.15)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = '0 0.125rem 0.25rem rgba(0, 0, 0, 0.075)';
        });
    });
}

// Функция для обновления статуса анализа
function updateAnalysisStatus(status) {
    const statusElement = document.querySelector('.alert-success strong');
    if (statusElement) {
        statusElement.textContent = `Статус: ${status}`;
    }
}

// Функция для добавления новых нарушений
function addViolation(title, description, law, severity = 'warning') {
    const violationsContainer = document.querySelector('.list-group');
    if (violationsContainer) {
        const violationItem = document.createElement('div');
        violationItem.className = `list-group-item list-group-item-${severity}`;
        violationItem.innerHTML = `
            <h5>${title}</h5>
            <p>${description}</p>
            <small class="text-muted">${law}</small>
        `;
        violationsContainer.appendChild(violationItem);
    }
} 