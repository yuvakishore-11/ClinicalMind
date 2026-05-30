import os
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .serializers import AnalyzeRequestSerializer, DischargeAnalysisSerializer
from .models import DischargeAnalysis
from .llm_extractor import extract_clinical_entities
from .risk_scorer import compute_final_risk


class AnalyzeView(APIView):
    """
    POST /analyze/
    Body: { "text": "<discharge summary>" }
    Returns structured clinical entities + risk score, persisted to PostgreSQL.
    """

    def post(self, request):
        req_serializer = AnalyzeRequestSerializer(data=request.data)
        if not req_serializer.is_valid():
            return Response(req_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        discharge_text = req_serializer.validated_data["text"]
        provider = os.getenv("LLM_PROVIDER", "openai").lower()

        try:
            extracted = extract_clinical_entities(discharge_text)
        except Exception as exc:
            return Response(
                {"error": f"LLM extraction failed: {str(exc)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        risk_result = compute_final_risk(extracted)

        analysis = DischargeAnalysis.objects.create(
            raw_text=discharge_text,
            diagnosis=extracted.get("diagnosis", ""),
            secondary_diagnoses=extracted.get("secondary_diagnoses", []),
            medications=extracted.get("medications", []),
            follow_up=extracted.get("follow_up", []),
            llm_risk=risk_result["llm_risk"],
            rule_risk=risk_result["rule_risk"],
            final_risk_level=risk_result["final_risk_level"],
            risk_rationale=risk_result["risk_rationale"],
            llm_provider=provider,
        )

        out_serializer = DischargeAnalysisSerializer(analysis)
        return Response(out_serializer.data, status=status.HTTP_201_CREATED)


class AnalysisListView(APIView):
    """GET /analyses/ — paginated list of past analyses."""

    def get(self, request):
        analyses = DischargeAnalysis.objects.all()[:50]
        serializer = DischargeAnalysisSerializer(analyses, many=True)
        return Response(serializer.data)


class AnalysisDetailView(APIView):
    """GET /analyses/<id>/ — retrieve a single analysis."""

    def get(self, request, pk):
        try:
            analysis = DischargeAnalysis.objects.get(pk=pk)
        except DischargeAnalysis.DoesNotExist:
            return Response({"error": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = DischargeAnalysisSerializer(analysis)
        return Response(serializer.data)
