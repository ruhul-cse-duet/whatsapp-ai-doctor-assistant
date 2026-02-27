"""
Token Usage & AI Service unit tests (no real DB or LLM needed).
Run: pytest tests/ -v
"""
from app.services.ai_service import extract_appointment_data, clean_response


class TestAppointmentExtraction:
    def test_extracts_valid_appointment(self):
        text = """
        Perfecto, le agendaremos para el miércoles.
        <APPOINTMENT_DATA>
        {
          "wants_appointment": true,
          "patient_name": "Juan Pérez",
          "preferred_datetime": "2024-12-18T11:00:00",
          "reason": "dolor de estómago",
          "confirmed": true
        }
        </APPOINTMENT_DATA>
        """
        result = extract_appointment_data(text)
        assert result is not None
        assert result["patient_name"] == "Juan Pérez"
        assert result["confirmed"] is True

    def test_returns_none_when_no_block(self):
        text = "Hola, ¿en qué le puedo ayudar?"
        assert extract_appointment_data(text) is None

    def test_clean_response_removes_block(self):
        text = "Su cita está confirmada.\n<APPOINTMENT_DATA>{}</APPOINTMENT_DATA>"
        cleaned = clean_response(text)
        assert "<APPOINTMENT_DATA>" not in cleaned
        assert "Su cita está confirmada." in cleaned

    def test_handles_malformed_json(self):
        text = "<APPOINTMENT_DATA>{ invalid }</APPOINTMENT_DATA>"
        assert extract_appointment_data(text) is None
