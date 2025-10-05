# backend/app/api/v1/endpoints/validation.py
from fastapi import APIRouter, HTTPException
from app.schemas.hypothesis import Hypothesis, ValidationReport, ValidationResult
from app.services.prolog_service import prolog_service # Singleton instance

router = APIRouter()

@router.post("/validate", response_model=ValidationReport)
async def validate_hypothesis(hypothesis: Hypothesis):
    """
    Validates a user-submitted hypothesis against the Prolog knowledge base
    and calculates a confidence score from the p-value.
    """
    try:
        # Sanitize inputs for the Prolog query
        snp = hypothesis.snp.lower().replace("'", "\\'")
        trait = hypothesis.trait.lower().replace("'", "\\'")
        
        # We need to query for PMID and PValue to build the report
        prolog_query = f"association(PMID, '{snp}', _, '{trait}', PValue)."
        
        solutions = prolog_service.run_query(prolog_query)
        
        is_supported = len(solutions) > 0
        evidence = []
        confidence = 0.0

        if is_supported:
            # --- MODIFICATION: Calculate confidence from p-value ---
            valid_p_values = []
            for sol in solutions:
                # The p_value_log comes back from Prolog as 'PValue'
                p_value_log = sol.get('PValue')
                pmid = sol.get('PMID', 0) # Default to 0 if PMID not found
                
                # Add the raw evidence to our list for the report
                evidence.append(ValidationResult(pmid=pmid, p_value_log=p_value_log if isinstance(p_value_log, float) else 'na'))
                
                # Only consider numeric p-values for calculation
                if isinstance(p_value_log, float):
                    valid_p_values.append(p_value_log)

            if valid_p_values:
                # Find the most significant (most negative) p-value
                most_significant_log_p = min(valid_p_values)
                # --- MODIFICATION: Made the score more generous by dividing by 20 instead of 50 ---
                confidence = min(1.0, -most_significant_log_p / 20.0)
        
        explanation = (
            f"Found {len(solutions)} supporting publication(s) for the association "
            f"between {hypothesis.snp} and {hypothesis.trait}."
            if is_supported else
            "No direct evidence for this association was found in the knowledge base."
        )
        
        report = ValidationReport(
            hypothesis=hypothesis,
            is_supported=is_supported,
            supporting_evidence=evidence,
            confidence_score=confidence,
            explanation=explanation,
        )
        return report
    except Exception as e:
        # Log the exception for debugging
        print(f"Validation error: {e}")
        raise HTTPException(status_code=500, detail="An internal error occurred during validation.")

