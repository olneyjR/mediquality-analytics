"""
Run Great Expectations validation checkpoints
Returns non-zero exit code if validations fail
"""

import great_expectations as gx
import sys
import json
from pathlib import Path
from datetime import datetime

def run_checkpoint(context, checkpoint_name: str) -> dict:
    """
    Run a GE checkpoint and return results
    
    Args:
        context: GE DataContext
        checkpoint_name: Name of checkpoint to run
    
    Returns:
        dict with success status and results
    """
    print(f"\n{'='*60}")
    print(f"Running checkpoint: {checkpoint_name}")
    print(f"{'='*60}")
    
    try:
        checkpoint = context.get_checkpoint(checkpoint_name)
        result = checkpoint.run()
        
        success = result["success"]
        
        print(f"\n✅ Checkpoint: {checkpoint_name}")
        print(f"   Success: {success}")
        print(f"   Results: {len(result['run_results'])} validation(s)")
        
        # Print validation details
        for validation_id, validation_result in result['run_results'].items():
            validation_success = validation_result['validation_result']['success']
            stats = validation_result['validation_result']['statistics']
            
            print(f"\n   Validation: {validation_id}")
            print(f"      Success: {validation_success}")
            print(f"      Evaluated Expectations: {stats['evaluated_expectations']}")
            print(f"      Successful Expectations: {stats['successful_expectations']}")
            print(f"      Failed Expectations: {stats['unsuccessful_expectations']}")
            print(f"      Success Percent: {stats['success_percent']:.2f}%")
            
            # Show failed expectations
            if not validation_success:
                results = validation_result['validation_result']['results']
                failed = [r for r in results if not r['success']]
                
                print(f"\n      ⚠️  Failed Expectations:")
                for fail in failed[:5]:  # Show first 5 failures
                    print(f"         - {fail['expectation_config']['expectation_type']}")
                    if 'exception_info' in fail:
                        print(f"           {fail['exception_info']['raised_exception']}")
        
        return {
            'checkpoint_name': checkpoint_name,
            'success': success,
            'timestamp': datetime.now().isoformat(),
            'results': result
        }
        
    except Exception as e:
        print(f"\n❌ Error running checkpoint {checkpoint_name}: {e}")
        return {
            'checkpoint_name': checkpoint_name,
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


def save_results(results: list, output_dir: str = "/opt/airflow/lakehouse/data_quality_reports"):
    """Save validation results to JSON"""
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = output_path / f"validation_results_{timestamp}.json"
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📊 Results saved to: {output_file}")
    return output_file


def main():
    """Run all data quality checkpoints"""
    
    print("🔍 Starting Data Quality Validation")
    print(f"Timestamp: {datetime.now().isoformat()}\n")
    
    # Initialize context
    context = gx.get_context(project_root_dir="/opt/airflow/great_expectations")
    
    # Define checkpoints to run in order
    checkpoints = [
        'bronze_checkpoint',
        'silver_checkpoint',
        'gold_checkpoint'
    ]
    
    all_results = []
    all_success = True
    
    # Run each checkpoint
    for checkpoint_name in checkpoints:
        result = run_checkpoint(context, checkpoint_name)
        all_results.append(result)
        
        if not result['success']:
            all_success = False
    
    # Save results
    save_results(all_results)
    
    # Print summary
    print(f"\n{'='*60}")
    print("VALIDATION SUMMARY")
    print(f"{'='*60}")
    
    for result in all_results:
        status = "✅ PASS" if result['success'] else "❌ FAIL"
        print(f"{status} - {result['checkpoint_name']}")
    
    print(f"\nOverall Status: {'✅ ALL PASSED' if all_success else '❌ SOME FAILED'}")
    
    # Exit with error code if any validations failed
    sys.exit(0 if all_success else 1)


if __name__ == "__main__":
    main()