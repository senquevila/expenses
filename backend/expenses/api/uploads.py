# django imports
from django.http import FileResponse, Http404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

# models import
from expenses.models import Upload, UploadTemplate
from expenses.serializers import (
    UploadSerializer,
    UploadStep1InputSerializer,
    UploadStep1Serializer,
    UploadStep2Serializer,
    UploadTemplateSerializer,
)
from expenses.services.dashboard import upload_gaps
from expenses.services.uploads import process_upload_result


class UploadViewSet(viewsets.ModelViewSet):
    queryset = Upload.objects.filter(start_date__gte="2026-01-01")
    serializer_class = UploadSerializer
    filter_backends = [OrderingFilter]
    ordering_fields = ["end_date", "start_date", "created"]
    ordering = ["-created"]

    def get_queryset(self):
        qs = super().get_queryset()
        identifier = self.request.query_params.get("identifier")
        upload_type = self.request.query_params.get("upload_type")
        if identifier:
            qs = qs.filter(identifier=identifier)
        if upload_type:
            qs = qs.filter(template__upload_type__iexact=upload_type)
        return qs

    def get_serializer_class(self):
        if self.action == "post_upload_step1":
            return UploadStep1Serializer
        return super().get_serializer_class()

    @action(detail=False, methods=["post"], url_path="step1")
    def post_upload_step1(self, request, *args, **kwargs):
        """
        This is the first step of the upload process. It receives the file and returns the file name and the number of
        rows in the file.
        """
        input_serializer = UploadStep1InputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        upload = Upload.objects.create(file=data["file"], identifier=data["identifier"])
        output_serializer = self.get_serializer(upload)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="step2")
    def post_upload_step2(self, request, pk=None, *args, **kwargs):
        """
        This is the second step of the upload process. It retrieves the Upload instance by ID, updates its result with
        the provided payload, and returns the updated upload data.
        """
        upload = self.get_object()
        input_serializer = UploadStep2Serializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        upload.result = input_serializer.validated_data["result"]
        upload.template = input_serializer.validated_data.get("template")
        if upload.template:
            upload.identifier = upload.template.name  # keep the label in step with the template
        upload.upload_status = Upload.UploadStatus.PROCESSING
        upload.save(update_fields=["result", "template", "identifier", "upload_status"])
        process_upload_result(upload)
        output_serializer = self.get_serializer(upload)
        return Response(output_serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="file")
    def get_file(self, request, pk=None, *args, **kwargs):
        """Original CSV, so a PENDING/FAILED upload can be parsed again and resumed at step2."""
        upload = self.get_object()
        if not upload.file:
            raise Http404
        return FileResponse(upload.file.open("rb"), as_attachment=True, filename=upload.file.name.split("/")[-1])

    @action(detail=False, methods=["get"], url_path="identifiers")
    def get_identifiers(self, request, pk=None, *args, **kwargs):
        """
        This endpoint retrieves all unique identifiers from the Upload instances.
        """
        identifiers = Upload.objects.filter(identifier__isnull=False).values_list("identifier", flat=True).distinct()
        return Response(data={"identifiers": list(identifiers)}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="gaps")
    def gaps(self, request, *args, **kwargs):
        """Missing upload ranges per identifier for the current year.

        URL: GET /uploads/gaps/?include_current_month=true
        """
        today = timezone.localdate()
        include_current = request.query_params.get("include_current_month") == "true"
        return Response(upload_gaps(today.year, today, include_current), status=status.HTTP_200_OK)


class UploadTemplateViewSet(viewsets.ModelViewSet):
    """Templates, newest first. ?active=true returns only the ones the upload form can apply."""

    queryset = UploadTemplate.objects.all()
    serializer_class = UploadTemplateSerializer
    pagination_class = None

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("active") == "true":
            qs = qs.filter(active=True)
        return qs
