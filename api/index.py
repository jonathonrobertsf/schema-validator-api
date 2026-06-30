from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Set
import csv
from enum import Enum
from pathlib import Path
import json

app = FastAPI(
    title="Schema.org Validator API",
    description="Validates SEO schema against schema.org documentation",
    version="1.0.0"
)


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationIssue(BaseModel):
    severity: ValidationSeverity
    field: str
    message: str
    suggestion: str = None


class ValidationResult(BaseModel):
    valid: bool
    schema_type: str
    issues: List[ValidationIssue]
    warnings: List[ValidationIssue]
    info: List[ValidationIssue]


class SchemaRequest(BaseModel):
    schema_data: Dict[str, Any]


# Load all schema.org types from CSV
SCHEMA_ORG_TYPES: Set[str] = set()
SCHEMA_ORG_DEFINITIONS = {}

def load_schema_types():
    """Load all schema.org types from the CSV file."""
    csv_path = Path(__file__).parent.parent / "schema_types.csv"
    if csv_path.exists():
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                label = row.get('label', '')
                if label:
                    SCHEMA_ORG_TYPES.add(label)
                    # Extract properties if available
                    properties = row.get('properties', '')
                    if properties:
                        prop_list = [p.split('/')[-1] for p in properties.split(', ') if p]
                        SCHEMA_ORG_DEFINITIONS[label] = {
                            "properties": prop_list,
                            "comment": row.get('comment', ''),
                            "subTypeOf": row.get('subTypeOf', '').split('/')[-1] if row.get('subTypeOf') else ''
                        }
    print(f"Loaded {len(SCHEMA_ORG_TYPES)} schema.org types")

# Load types on startup
load_schema_types()

# Common schema.org types with detailed validation rules (enhanced definitions)
DETAILED_DEFINITIONS = {
    "Organization": {
        "required": ["name"],
        "recommended": ["url", "logo", "contactPoint"],
        "optional": ["address", "sameAs", "description"]
    },
    "Person": {
        "required": ["name"],
        "recommended": ["url", "jobTitle", "worksFor"],
        "optional": ["address", "sameAs", "description", "birthDate"]
    },
    "Article": {
        "required": ["headline", "author", "datePublished", "publisher"],
        "recommended": ["image", "description"],
        "optional": ["dateModified", "mainEntityOfPage", "keywords"]
    },
    "BlogPosting": {
        "required": ["headline", "author", "datePublished", "publisher"],
        "recommended": ["image", "description"],
        "optional": ["dateModified", "mainEntityOfPage", "keywords"]
    },
    "NewsArticle": {
        "required": ["headline", "author", "datePublished", "publisher"],
        "recommended": ["image", "description", "dateline"],
        "optional": ["dateModified", "mainEntityOfPage", "keywords"]
    },
    "Product": {
        "required": ["name", "description"],
        "recommended": ["image", "offers", "brand"],
        "optional": ["sku", "mpn", "aggregateRating", "review"]
    },
    "LocalBusiness": {
        "required": ["name", "address"],
        "recommended": ["telephone", "openingHoursSpecification", "priceRange"],
        "optional": ["image", "geo", "url"]
    },
    "Restaurant": {
        "required": ["name", "address"],
        "recommended": ["telephone", "openingHoursSpecification", "priceRange", "servesCuisine"],
        "optional": ["image", "geo", "url", "menu"]
    },
    "WebSite": {
        "required": ["name", "url"],
        "recommended": ["description", "potentialAction"],
        "optional": ["author", "publisher", "alternateName"]
    },
    "BreadcrumbList": {
        "required": ["itemListElement"],
        "recommended": [],
        "optional": ["description"]
    },
    "FAQPage": {
        "required": ["mainEntity"],
        "recommended": ["description"],
        "optional": []
    },
    "HowTo": {
        "required": ["name", "step"],
        "recommended": ["description", "image", "totalTime"],
        "optional": ["tool", "supply", "estimatedCost"]
    },
    "Event": {
        "required": ["name", "startDate", "location"],
        "recommended": ["endDate", "description", "image", "offers"],
        "optional": ["organizer", "performer", "eventStatus"]
    },
    "JobPosting": {
        "required": ["title", "description", "hiringOrganization", "datePosted", "validThrough"],
        "recommended": ["employmentType", "jobLocation", "baseSalary"],
        "optional": ["applicantLocationRequirements", "skills", "experienceRequirements"]
    },
    "Review": {
        "required": ["itemReviewed", "reviewRating", "author"],
        "recommended": ["description", "publisher"],
        "optional": ["reviewBody", "datePublished"]
    },
    "AggregateRating": {
        "required": ["ratingValue", "reviewCount"],
        "recommended": ["bestRating", "worstRating", "itemReviewed"],
        "optional": ["ratingCount"]
    },
    "Book": {
        "required": ["name", "author"],
        "recommended": ["isbn", "datePublished", "publisher", "image"],
        "optional": ["bookFormat", "numberOfPages", "inLanguage", "description"]
    },
    "Movie": {
        "required": ["name", "director"],
        "recommended": ["datePublished", "image", "description", "genre"],
        "optional": ["duration", "actor", "aggregateRating", "review"]
    },
    "MusicRecording": {
        "required": ["name"],
        "recommended": ["byArtist", "datePublished", "image", "duration"],
        "optional": ["album", "genre", "inAlbum", "isrcCode"]
    },
    "Recipe": {
        "required": ["name", "recipeInstructions"],
        "recommended": ["image", "description", "recipeIngredient", "cookTime", "prepTime"],
        "optional": ["nutrition", "recipeYield", "keywords", "author"]
    },
    "TVSeries": {
        "required": ["name"],
        "recommended": ["numberOfSeasons", "numberOfEpisodes", "image", "description"],
        "optional": ["actor", "director", "producer", "genre", "startDate"]
    },
    "Course": {
        "required": ["name"],
        "recommended": ["description", "provider", "courseCode", "hasCourseInstance"],
        "optional": ["educationalLevel", "inLanguage", "offers", "syllabusSections"]
    },
    "Place": {
        "required": ["name"],
        "recommended": ["address", "geo", "telephone", "url"],
        "optional": ["description", "image", "openingHoursSpecification", "aggregateRating"]
    },
    "Offer": {
        "required": ["price", "priceCurrency"],
        "recommended": ["availability", "itemOffered", "url", "seller"],
        "optional": ["priceValidUntil", "aggregateRating", "review"]
    }
}


def validate_schema_structure(schema_data: Dict[str, Any]) -> ValidationResult:
    """Validates schema.org structure against known definitions."""
    issues = []
    warnings = []
    info = []
    
    # Check if @context is present and correct
    if "@context" not in schema_data:
        issues.append(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            field="@context",
            message="Missing @context property",
            suggestion="Add '@context': 'https://schema.org' to your schema"
        ))
    elif schema_data["@context"] != "https://schema.org":
        warnings.append(ValidationIssue(
            severity=ValidationSeverity.WARNING,
            field="@context",
            message=f"Unexpected @context value: {schema_data['@context']}",
            suggestion="Use '@context': 'https://schema.org' for standard schema.org validation"
        ))
    
    # Check if @graph is present (multiple schema objects)
    if "@graph" in schema_data:
        if not isinstance(schema_data["@graph"], list):
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                field="@graph",
                message="@graph must be an array of schema objects",
                suggestion="Use '@graph': [{'@type': '...'}, ...]"
            ))
            return ValidationResult(
                valid=False,
                schema_type="graph",
                issues=issues,
                warnings=warnings,
                info=info
            )
        
        # Validate each item in @graph
        all_valid = True
        graph_results = []
        for idx, item in enumerate(schema_data["@graph"]):
            if not isinstance(item, dict):
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    field=f"@graph[{idx}]",
                    message=f"Item at index {idx} is not a valid object",
                    suggestion="Each item in @graph must be a valid schema object"
                ))
                all_valid = False
                continue
            
            result = validate_single_schema(item)
            issues.extend([ValidationIssue(**i.dict()) for i in result.issues])
            warnings.extend([ValidationIssue(**i.dict()) for i in result.warnings])
            info.extend([ValidationIssue(**i.dict()) for i in result.info])
            graph_results.append(result)
            if not result.valid:
                all_valid = False
        
        info.append(ValidationIssue(
            severity=ValidationSeverity.INFO,
            field="@graph",
            message=f"Validated {len(schema_data['@graph'])} schema objects in @graph",
            suggestion=f"{'All objects are valid' if all_valid else 'Some objects have validation issues'}"
        ))
        
        return ValidationResult(
            valid=all_valid,
            schema_type="graph",
            issues=issues,
            warnings=warnings,
            info=info
        )
    
    # Check if @type is present
    if "@type" not in schema_data:
        issues.append(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            field="@type",
            message="Missing @type property",
            suggestion="Add '@type' to specify the schema.org type (e.g., 'Organization', 'Article')"
        ))
        return ValidationResult(
            valid=False,
            schema_type="unknown",
            issues=issues,
            warnings=warnings,
            info=info
        )
    
    return validate_single_schema(schema_data)


def validate_single_schema(schema_data: Dict[str, Any]) -> ValidationResult:
    """Validates a single schema.org object."""
    issues = []
    warnings = []
    info = []
    
    # Handle single @type or array of @type values
    schema_type_value = schema_data["@type"]
    if isinstance(schema_type_value, str):
        schema_types = [schema_type_value]
    elif isinstance(schema_type_value, list):
        schema_types = schema_type_value
    else:
        issues.append(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            field="@type",
            message="@type must be a string or array of strings",
            suggestion="Use '@type': 'Organization' or '@type': ['Organization', 'LocalBusiness']"
        ))
        return ValidationResult(
            valid=False,
            schema_type="invalid",
            issues=issues,
            warnings=warnings,
            info=info
        )
    
    # Validate each type
    invalid_types = []
    valid_types = []
    for schema_type in schema_types:
        if schema_type not in SCHEMA_ORG_TYPES:
            invalid_types.append(schema_type)
        else:
            valid_types.append(schema_type)
    
    if invalid_types:
        issues.append(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            field="@type",
            message=f"Invalid schema type(s): {', '.join(invalid_types)}",
            suggestion=f"Choose valid schema.org types from the {len(SCHEMA_ORG_TYPES)} available types"
        ))
    
    # Use the first valid type for detailed validation
    primary_type = valid_types[0] if valid_types else schema_types[0]
    
    if len(schema_types) > 1:
        info.append(ValidationIssue(
            severity=ValidationSeverity.INFO,
            field="@type",
            message=f"Multiple types detected: {', '.join(schema_types)}",
            suggestion="Validating against primary type: " + primary_type
        ))
    
    if primary_type in DETAILED_DEFINITIONS:
        # Use detailed validation for common types
        definition = DETAILED_DEFINITIONS[primary_type]
        for required_field in definition["required"]:
            if required_field not in schema_data:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    field=required_field,
                    message=f"Missing required field: {required_field}",
                    suggestion=f"Add '{required_field}' to your {primary_type} schema"
                ))
        
        # Validate recommended fields
        for recommended_field in definition["recommended"]:
            if recommended_field not in schema_data:
                warnings.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    field=recommended_field,
                    message=f"Missing recommended field: {recommended_field}",
                    suggestion=f"Consider adding '{recommended_field}' for better SEO"
                ))
        
        # Check for unknown fields
        known_fields = definition["required"] + definition["recommended"] + definition["optional"]
        known_fields.extend(["@context", "@type"])
        for field in schema_data:
            if field not in known_fields and not field.startswith("@"):
                info.append(ValidationIssue(
                    severity=ValidationSeverity.INFO,
                    field=field,
                    message=f"Field '{field}' is not a standard property for {primary_type}",
                    suggestion="Verify this property exists in schema.org documentation"
                ))
    else:
        # Basic validation for other schema.org types
        if primary_type in SCHEMA_ORG_DEFINITIONS:
            definition = SCHEMA_ORG_DEFINITIONS[primary_type]
            known_properties = definition.get("properties", [])
            known_properties.extend(["@context", "@type"])
            
            # Check for unknown fields
            for field in schema_data:
                if field not in known_properties and not field.startswith("@"):
                    info.append(ValidationIssue(
                        severity=ValidationSeverity.INFO,
                        field=field,
                        message=f"Field '{field}' may not be a standard property for {primary_type}",
                        suggestion=f"Check schema.org documentation for {primary_type} properties"
                    ))
        
        # Add info about the type
        info.append(ValidationIssue(
            severity=ValidationSeverity.INFO,
            field="@type",
            message=f"Using basic validation for {primary_type}",
            suggestion="This type is valid but detailed field validation is not available. Check schema.org for specific requirements."
        ))
    
    # Validate specific field formats
    if "url" in schema_data and schema_data["url"]:
        if not isinstance(schema_data["url"], str) or not schema_data["url"].startswith(("http://", "https://")):
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                field="url",
                message="URL must be a valid HTTP/HTTPS URL",
                suggestion="Ensure URL starts with http:// or https://"
            ))
    
    if "datePublished" in schema_data and schema_data["datePublished"]:
        if not isinstance(schema_data["datePublished"], str):
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                field="datePublished",
                message="datePublished must be a string in ISO 8601 format",
                suggestion="Use format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS"
            ))
    
    if "image" in schema_data and schema_data["image"]:
        if isinstance(schema_data["image"], str):
            if not schema_data["image"].startswith(("http://", "https://")):
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    field="image",
                    message="Image URL must be a valid HTTP/HTTPS URL",
                    suggestion="Ensure image URL starts with http:// or https://"
                ))
        elif isinstance(schema_data["image"], list):
            for img in schema_data["image"]:
                if isinstance(img, dict) and "url" in img:
                    if not img["url"].startswith(("http://", "https://")):
                        issues.append(ValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            field="image",
                            message="Image URL must be a valid HTTP/HTTPS URL",
                            suggestion="Ensure image URL starts with http:// or https://"
                        ))
    
    is_valid = len(issues) == 0
    
    return ValidationResult(
        valid=is_valid,
        schema_type=primary_type,
        issues=issues,
        warnings=warnings,
        info=info
    )


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Schema.org Validator API",
        "version": "1.0.0",
        "endpoints": {
            "validate": "/validate",
            "health": "/health",
            "supported_types": "/types"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/types")
async def get_supported_types():
    """Returns list of all supported schema.org types."""
    return {
        "supported_types": sorted(list(SCHEMA_ORG_TYPES)),
        "count": len(SCHEMA_ORG_TYPES),
        "detailed_validation_types": list(DETAILED_DEFINITIONS.keys())
    }


@app.post("/validate", response_model=ValidationResult)
async def validate_schema(request: SchemaRequest):
    """
    Validates schema.org JSON-LD data.
    
    Accepts schema.org JSON-LD data and validates it against schema.org documentation.
    Returns detailed validation results including errors, warnings, and info messages.
    """
    try:
        result = validate_schema_structure(request.schema_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation error: {str(e)}")


# Vercel serverless function handler
def handler(event, context):
    """Vercel serverless function handler."""
    from mangum import ASGI
    asgi_app = ASGI(app)
    return asgi_app(event, context)
