// Smart Parking Management System
// Main JS Logic

document.addEventListener('DOMContentLoaded', () => {
    console.log('Smartark initialized');
    
    // Add subtle hover effects or transitions if needed
    const glassCards = document.querySelectorAll('.glass-card');
    glassCards.forEach(card => {
        card.addEventListener('mouseenter', () => {
            card.style.borderColor = 'rgba(255, 255, 255, 0.2)';
        });
        card.addEventListener('mouseleave', () => {
            card.style.borderColor = 'rgba(255, 255, 255, 0.1)';
        });
    });
});
