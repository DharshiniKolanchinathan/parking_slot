from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import User, ParkingArea, ParkingSlot, Booking
from django.db.models import Count, Q

def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role', 'user')
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
        else:
            user = User.objects.create_user(username=username, password=password, role=role)
            login(request, user)
            return redirect('home')
    return render(request, 'parking/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('home')
        messages.error(request, 'Invalid credentials')
    return render(request, 'parking/login.html')

@login_required
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def home_view(request):
    user = request.user
    context = {}
    
    # Common Filter Params
    date_filter = request.GET.get('date')
    user_search = request.GET.get('user')
    area_filter = request.GET.get('area')
    
    if user.role == 'super_admin':
        bookings = Booking.objects.all().exclude(status='cancelled')
        if date_filter:
            bookings = bookings.filter(booking_time__date=date_filter)
        if user_search:
            bookings = bookings.filter(user__username__icontains=user_search)
        if area_filter:
            bookings = bookings.filter(parking_slot__parking_area_id=area_filter)
            
        context['total_areas'] = ParkingArea.objects.count()
        context['total_slots'] = ParkingSlot.objects.count()
        context['occupied_slots'] = ParkingSlot.objects.filter(status='occupied').count()
        context['available_slots'] = ParkingSlot.objects.filter(status='available').count()
        context['total_bookings'] = Booking.objects.count()
        context['recent_bookings'] = bookings.order_by('-booking_time')[:10]
        context['areas'] = ParkingArea.objects.all()
        return render(request, 'parking/super_admin_dashboard.html', context)
    
    elif user.role == 'parking_admin':
        area = ParkingArea.objects.filter(admin=user).first()
        if area:
            bookings = Booking.objects.filter(parking_slot__parking_area=area).exclude(status='cancelled')
            if date_filter:
                bookings = bookings.filter(booking_time__date=date_filter)
            if user_search:
                bookings = bookings.filter(user__username__icontains=user_search)
                
            context['area'] = area
            context['total_slots'] = area.slots.count()
            context['occupied_slots'] = area.slots.filter(status='occupied').count()
            context['available_slots'] = area.slots.filter(status='available').count()
            context['reservations'] = bookings.order_by('-booking_time')
        return render(request, 'parking/parking_admin_dashboard.html', context)
    
    else: # Normal User
        bookings = Booking.objects.filter(user=user).order_by('-booking_time')
        if date_filter:
            bookings = bookings.filter(booking_time__date=date_filter)
            
        context['history'] = bookings
        context['areas'] = ParkingArea.objects.all()
        return render(request, 'parking/user_dashboard.html', context)

# Super Admin Views
@login_required
def manage_areas(request):
    if request.user.role != 'super_admin':
        return redirect('home')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        name = request.POST.get('name')
        location = request.POST.get('location')
        admin_id = request.POST.get('admin_id')
        area_id = request.POST.get('area_id')
        
        if action == 'create':
            admin = User.objects.get(id=admin_id) if admin_id else None
            ParkingArea.objects.create(name=name, location=location, admin=admin)
            messages.success(request, 'Parking Area created successfully')
            
        elif action == 'edit':
            area = get_object_or_404(ParkingArea, id=area_id)
            area.name = name
            area.location = location
            area.admin = User.objects.get(id=admin_id) if admin_id else None
            area.save()
            messages.success(request, 'Parking Area updated successfully')
            
        elif action == 'delete':
            area = get_object_or_404(ParkingArea, id=area_id)
            area.delete()
            messages.success(request, 'Parking Area and all related data deleted')
    
    areas = ParkingArea.objects.all()
    # Find admins who don't have an area OR are the admin of the current area we're editing?
    # Actually, the user can reassign admins. I'll pass all admins to the template.
    admins = User.objects.filter(role='parking_admin')
    return render(request, 'parking/manage_areas.html', {'areas': areas, 'admins': admins})

@login_required
def manage_admins(request):
    if request.user.role != 'super_admin':
        return redirect('home')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        username = request.POST.get('username')
        password = request.POST.get('password')
        admin_id = request.POST.get('admin_id')
        area_id = request.POST.get('area_id')
        
        if action == 'create':
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists')
            else:
                new_admin = User.objects.create_user(username=username, password=password, role='parking_admin')
                if area_id:
                    ParkingArea.objects.filter(id=area_id).update(admin=new_admin)
                messages.success(request, 'Parking Admin created successfully')
        
        elif action == 'edit':
            user_to_edit = get_object_or_404(User, id=admin_id)
            if User.objects.filter(username=username).exclude(id=admin_id).exists():
                messages.error(request, 'Username already exists')
            else:
                user_to_edit.username = username
                if password:
                    user_to_edit.set_password(password)
                user_to_edit.save()
                
                # Update Area assignment
                # Remove previous assignment for this admin
                ParkingArea.objects.filter(admin=user_to_edit).update(admin=None)
                if area_id:
                    # Remove previous admin from target area if any (OneToOne handles this but safe check)
                    ParkingArea.objects.filter(id=area_id).update(admin=user_to_edit)
                    
                messages.success(request, 'Admin updated successfully')
                
        elif action == 'delete':
            user_to_delete = get_object_or_404(User, id=admin_id)
            if user_to_delete.role == 'super_admin':
                messages.error(request, 'Cannot delete Super Admin')
            else:
                # SET_NULL is handled by DB but we can be explicit
                user_to_delete.delete()
                messages.success(request, 'Admin deleted successfully')
    
    admins = User.objects.filter(role='parking_admin')
    # Use Q to find unassigned areas OR the area currently assigned to each admin in a single query?
    # Better to just send all areas to template and handle logic there or send unassigned ones.
    unassigned_areas = ParkingArea.objects.filter(admin=None)
    
    return render(request, 'parking/manage_admins.html', {
        'admins': admins, 
        'unassigned_areas': unassigned_areas,
        'all_areas': ParkingArea.objects.all()
    })

# Parking Admin Views
@login_required
def slot_management(request):
    if request.user.role != 'parking_admin':
        return redirect('home')
    area = ParkingArea.objects.filter(admin=request.user).first()
    if not area:
        messages.error(request, 'No parking area assigned to you')
        return redirect('home')
    
    if request.method == 'POST':
        slot_number = request.POST.get('slot_number')
        action = request.POST.get('action')
        if action == 'add':
            ParkingSlot.objects.get_or_create(parking_area=area, slot_number=slot_number)
        elif action == 'remove':
            ParkingSlot.objects.filter(parking_area=area, slot_number=slot_number).delete()
    
    slots = area.slots.all().order_by('slot_number')
    return render(request, 'parking/slot_management.html', {'area': area, 'slots': slots})

@login_required
def mark_entry_exit(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'entry':
            booking.entry_time = timezone.now()
            booking.parking_slot.status = 'occupied'
            booking.parking_slot.save()
            booking.save()
        elif action == 'exit':
            booking.exit_time = timezone.now()
            booking.status = 'completed'
            booking.parking_slot.status = 'available'
            booking.parking_slot.save()
            booking.save()
    return redirect('home')

# User Views
@login_required
def area_list(request):
    areas = ParkingArea.objects.all()
    return render(request, 'parking/area_list.html', {'areas': areas})

@login_required
def slot_list(request, area_id):
    area = get_object_or_404(ParkingArea, id=area_id)
    slots = area.slots.filter(status='available')
    return render(request, 'parking/slot_list.html', {'area': area, 'slots': slots})

@login_required
def book_slot(request, slot_id):
    slot = get_object_or_404(ParkingSlot, id=slot_id)
    if slot.status == 'available':
        Booking.objects.create(user=request.user, parking_slot=slot)
        slot.status = 'reserved'
        slot.save()
        messages.success(request, 'Slot booked successfully!')
    else:
        messages.error(request, 'Slot is not available')
    return redirect('home')

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.status == 'active':
        booking.status = 'cancelled'
        booking.parking_slot.status = 'available'
        booking.parking_slot.save()
        booking.save()
        messages.success(request, 'Booking cancelled')
    return redirect('home')
