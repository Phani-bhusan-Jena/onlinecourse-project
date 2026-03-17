from django.shortcuts import render, get_object_or_404
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views import generic
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from .models import Course, Enrollment, Submission, Choice, Question
import logging

logger = logging.getLogger(__name__)


def get_enrollment(user, course_id):
    course = get_object_or_404(Course, pk=course_id)
    try:
        enrollment = Enrollment.objects.get(user=user, course=course)
    except Enrollment.DoesNotExist:
        enrollment = None
    return enrollment


class CourseListView(generic.ListView):
    model = Course
    template_name = 'onlinecourse/course_list_bootstrap.html'
    context_object_name = 'course_list'


class CourseDetailView(generic.DetailView):
    model = Course
    template_name = 'onlinecourse/course_details_bootstrap.html'


def enroll(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    user = request.user
    if user.is_authenticated:
        if not Enrollment.objects.filter(user=user, course=course).exists():
            Enrollment.objects.create(user=user, course=course, mode='honor')
        return HttpResponseRedirect(reverse('onlinecourse:course_details', args=(course_id,)))
    return HttpResponseRedirect(reverse('onlinecourse:index'))


def submit(request, course_id):
    user = request.user
    course = get_object_or_404(Course, pk=course_id)
    enrollment = get_enrollment(user, course_id)

    if enrollment is None:
        return HttpResponseRedirect(reverse('onlinecourse:index'))

    submission = Submission.objects.create(enrollment=enrollment)

    selected_ids = []
    for key, values in request.POST.items():
        if key.startswith('choice'):
            for value in request.POST.getlist(key):
                selected_ids.append(int(value))
                try:
                    choice = Choice.objects.get(pk=int(value))
                    submission.choices.add(choice)
                except Choice.DoesNotExist:
                    pass

    submission.save()
    return HttpResponseRedirect(
        reverse('onlinecourse:show_exam_result', args=(course_id, submission.id))
    )


def show_exam_result(request, course_id, submission_id):
    course = get_object_or_404(Course, pk=course_id)
    submission = get_object_or_404(Submission, pk=submission_id)
    selected_ids = submission.choices.values_list('id', flat=True)

    total_score = 0
    max_score = 0
    questions = course.question_set.all()

    for question in questions:
        max_score += question.grade
        if question.is_get_score(selected_ids):
            total_score += question.grade

    context = {
        'course': course,
        'submission': submission,
        'selected_ids': selected_ids,
        'total_score': total_score,
        'max_score': max_score,
    }
    return render(request, 'onlinecourse/exam_result_bootstrap.html', context)
